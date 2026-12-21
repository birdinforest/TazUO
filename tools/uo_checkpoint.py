"""Durable queue checkpoints and read-only production progress checks for Cindy."""

import argparse
import fcntl
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
from collections import Counter
from pathlib import Path

BASE = (
    Path(__file__).resolve().parents[1] / "art/item/britain-other-statics-hd/comfy-ids"
)
PROBLEMS = (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError)


def atomic(path, data):
    with tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=".save-", delete=False
    ) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        if path.read_bytes() != data:
            raise OSError(f"Checkpoint readback failed: {path}")
    finally:
        tmp.unlink(missing_ok=True)


def validate(state, plan):
    units = state["units"]
    summary = state["summary"]
    if any(state[k] != plan[k] for k in ("ids", "policy", "version")) or list(
        units
    ) != list(plan["units"]):
        raise ValueError("Plan mismatch")
    counts = Counter()
    for key, u in units.items():
        if any(u[k] != plan["units"][key][k] for k in ("ids", "category")):
            raise ValueError("Unit mismatch")
        stage = u["stage"]
        if stage not in (
            "waiting",
            "retry-repair",
            "generated",
            "needs-repair",
            "repaired",
            "manual-review",
            "repair-failed",
            "failed",
            "incomplete",
        ):
            raise ValueError("Unknown unit stage")
        if stage in ("waiting", "retry-repair") and u["category"] in state["blocked"]:
            stage = "held"
        counts[stage] += len(u["ids"])
    waves = state["waves"]
    wave = waves[-1] if waves else {}
    if (
        summary["items"] != len(plan["ids"])
        or sum(counts.values()) != summary["items"]
        or summary["counts"] != counts
        or summary["batches"] != len(waves)
        or summary["phase"] != wave.get("phase", "planned")
        or summary.get("active") != wave.get("active")
        or summary["blocked"] != state["blocked"]
        or state["registered"] is not False
    ):
        raise ValueError("Inconsistent progress")
    if waves and (
        wave["phase"] not in ("generate", "initial", "repair", "recheck", "done")
        or not set(wave["keys"]) <= units.keys()
        or (wave.get("active") and wave["active"] not in wave["keys"])
    ):
        raise ValueError("Invalid active batch")
    return state


def encode(state):
    return (
        json.dumps(state, ensure_ascii=False, allow_nan=False, indent=2).encode()
        + b"\n"
    )


def mirror(path, data, stamp):
    record = {
        "sha256": hashlib.sha256(data).hexdigest(),
        "sourceNs": stamp,
        "data": data.decode(),
    }
    atomic(path, json.dumps(record, ensure_ascii=False).encode())


def decode_copy(path, plan):
    record = json.loads(path.read_bytes())
    data = record["data"].encode()
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError("Backup checksum mismatch")
    return record["sourceNs"], validate(json.loads(data), plan)


def persist(root, state):
    path = root / "queue.json"
    data = encode(state)
    atomic(path, data)
    mirror(root / "queue.backup.json", data, path.stat().st_mtime_ns)


def load(root, plan):
    """Never initialize a second run when a checkpoint has disappeared."""
    path = root / "queue.json"
    if path.exists():
        return validate(json.loads(path.read_bytes()), plan)
    if any(root.glob("batch-*")) or any(root.glob("queue.*.json")):
        raise ValueError(
            "Missing queue.json. Verify receipts and restore the checkpoint first."
        )
    return None


def restore(root):
    # Only called explicitly after the agent has reconciled outstanding receipts.
    with (root.parent / ".production-queue.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = json.loads((root / "plan.json").read_bytes())
        path = root / "queue.json"
        if path.exists():
            try:
                validate(json.loads(path.read_bytes()), plan)
            except (ValueError, TypeError, KeyError, IndexError, AttributeError):
                pass
            else:
                raise ValueError("Refusing to overwrite valid queue")
        copies = []
        for name in ("queue.backup.json", "queue.watch.json"):
            try:
                copies.append(decode_copy(root / name, plan))
            except PROBLEMS:
                continue
        if not copies:
            raise ValueError("No verified backup")
        stamp, state = max(copies, key=lambda x: x[0])
        if path.exists():
            atomic(root / f"damaged-{time.time_ns()}.json", path.read_bytes())
        persist(root, state)
        return {"restored": str(path), "sourceNs": stamp, "summary": state["summary"]}


def inspect(root, now, running):
    plan = json.loads((root / "plan.json").read_bytes())
    path = root / "queue.json"
    with path.open("rb") as f:
        stamp = os.fstat(f.fileno()).st_mtime_ns
        data = f.read()
    state = validate(json.loads(data), plan)
    s = state["summary"]
    age = now - stamp / 1e9
    pending = any(
        s["counts"].get(k)
        for k in ("waiting", "generated", "needs-repair", "repaired", "retry-repair")
    )
    active = pending or s["phase"] not in ("done", "planned") or not state["waves"]
    alerts = []
    if active and (not running or age > 900 or age < -60):
        alerts.append(
            "producer missing" if not running else "checkpoint stale or clock mismatch"
        )
    if age < 360 and (
        s.get("paused")
        or s["exceptions"]
        or s["blocked"]
        or s["astraOutstanding"]
        or not active
    ):
        alerts.append("check progress")
    watch = root / "queue.watch.json"
    try:
        saved, _ = decode_copy(watch, plan)
    except PROBLEMS:
        saved = None
    if saved is not None and saved > stamp:
        alerts.append("checkpoint went backwards")
    elif saved != stamp:
        mirror(watch, data, stamp)
    backup = root / "queue.backup.json"
    if backup.exists():
        try:
            decode_copy(backup, plan)
        except PROBLEMS:
            alerts.append("invalid backup")
    return {
        "queue": root.name,
        "ageSeconds": round(age),
        "active": s.get("active"),
        "phase": s["phase"],
        "alerts": alerts,
    }


def scan(base=BASE):
    commands = subprocess.check_output(["/bin/ps", "-ax", "-o", "command="], text=True)
    running = any(
        re.search(r"uo_production\.py\s", cmd)
        and not re.search(r"--(status|plan-only)", cmd)
        for cmd in commands.splitlines()
    )
    reports = []
    for root in sorted(base.iterdir()):
        if not re.fullmatch(r"queue-[0-9a-f]{16}", root.name):
            continue
        try:
            reports.append(inspect(root, time.time(), running))
        except PROBLEMS as exc:
            reports.append({"queue": root.name, "alerts": [str(exc)[:250]]})
    return {"running": running, "reports": reports}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--restore", metavar="QUEUE_NAME")
    args = cli.parse_args()
    if args.restore:
        if not re.fullmatch(r"queue-[0-9a-f]{16}", args.restore):
            cli.error("Invalid queue name")
        result = restore(BASE / args.restore)
    else:
        try:
            result = scan()
        except OSError as exc:
            result = {"running": False, "reports": [{"alerts": [str(exc)[:250]]}]}
    print(json.dumps(result, ensure_ascii=False))
