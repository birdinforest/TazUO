"""Process ID lists in resumable batches, or review a ready batch. One Astra repair round."""

import argparse
import fcntl
import hashlib
import re
from pathlib import Path

import uo_comfy_ids as batch
from art_storage import ensure_art_dir
from uo_astra_review import review, validate
from uo_collect import collect
from uo_comfy_ids import read, write
from uo_semantic import run_semantic, verify_inputs
from uo_sheets import compact_many


def verify_assets(root):
    folder = root / "sprites"
    report = read(folder / "report.json")
    verify_inputs(folder, report["ids"], report, read(folder / "input/metadata.json"))
    for code, row in report["checks"].items():
        if set(row["channels"]) != {"normal", "roughness", "faces", "ao"}:
            raise ValueError("Incomplete PBR channels " + code)
        for name, digest in row["channels"].items():
            path = folder / "4x" / f"{code}-{name}.png"
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Changed channel {path}")


def audit_many(roots, out):
    for root in roots:
        verify_assets(root)
    rows = review(compact_many(roots, out), "grid", out / "receipts")
    flags = {c: v for row in rows for c, v in row["flags"].items()}
    write(out / "production-flags.json", flags)
    return flags, rows


def audit(root, out):
    return audit_many([root], out)


def plan(report, flags):
    validate({"flags": [dict(v, id=c) for c, v in flags.items()]}, report["ids"])
    groups = {k: list(v["pieces"]) for k, v in report["groups"].items()}
    owners = {c: k for k, codes in groups.items() for c in codes}
    jobs = {}
    for c, row in flags.items():
        if row["issue"] == "uncertain":
            continue
        key = owners.get(c, c)
        if not re.fullmatch("[A-Za-z0-9_-]+", key):
            raise ValueError(key)
        jobs.setdefault(key, {})[c] = row
    ids = [c for c in report["ids"] if owners.get(c, c) in jobs]
    return {"ids": ids, "jobs": jobs}


def freeze(path, data):
    if path.exists():
        if read(path) != data:
            raise ValueError(f"Inputs changed, use a fresh batch: {path}")
    else:
        write(path, data)


def repair_unit(src, report, task, repair):
    ids = task["ids"]
    warnings = {}
    folder = repair / "sprites"
    for key, feedback in task["jobs"].items():
        job = folder / "jobs" / key
        job.mkdir(parents=True, exist_ok=True)
        freeze(job / "astra.json", feedback)
    if not (repair / "ready.json").exists():
        if batch.run(ids, None, None, folder, False, "windows"):
            raise RuntimeError("Repair incomplete, inspect repair/sprites/report.json")
        if run_semantic(folder, ids, batch.URL):
            raise RuntimeError("Windows semantic check incomplete")
        write(repair / "ready.json", ids)
    semantic_report = read(repair / "sprites-semantic-windows-v3/report.json")
    semantic = {
        k: v["semantic"]
        for k, v in {
            **semantic_report["groups"],
            **semantic_report["items"],
        }.items()
    }
    revised = read(folder / "report.json")
    if (
        revised["ids"] != ids
        or read(folder / "windows-extraction.json")["snapshot"]
        != read(src / "windows-extraction.json")["snapshot"]
    ):
        raise ValueError("Wrong repair set or MUL snapshot")
    for c in ids:
        if (src / "input" / (c + ".png")).read_bytes() != (
            folder / "input" / (c + ".png")
        ).read_bytes():
            raise ValueError("Original changed: " + c)
        if revised["checks"][c]["sha256"] == report["checks"][c]["sha256"]:
            raise ValueError("Unchanged candidate: " + c)
        warnings[c] = revised["checks"][c]["warnings"]
    return semantic, warnings


def process(root, dst, previous):
    src = root / "sprites"
    report = read(src / "report.json")
    status = read(root / "status.json")
    if (
        status["stage"] != "ready"
        or status["ids"] != report["ids"]
        or status["registered"]
    ):
        raise ValueError("Expected a ready, unregistered batch")
    if any(not re.fullmatch("[0-9A-F]{4}", c) for c in status["ids"]):
        raise ValueError("Invalid Graphic")
    known = root / "production-flags.json"
    if not known.is_file():
        known = root / "benchmark/production-flags.json"
    if previous is None and known.is_file():
        previous = known
    old = read(previous) if previous else {}
    plan(report, old)
    if set(status["ids"]) - set(batch.inventory()[2]["ids"]):
        raise ValueError("Registered or out-of-scope IDs")
    freeze(
        dst / "inputs.json",
        {
            "ids": status["ids"],
            "previous": old,
            "sha256": {c: v["sha256"] for c, v in report["checks"].items()},
        },
    )
    flags, rows = audit(root, dst / "initial")
    combined = {**old, **flags}
    for c, row in old.items():
        if combined[c]["issue"] == "uncertain":
            combined[c] = row
    task = plan(report, combined)
    freeze(dst / "repair-plan.json", dict(task, previous=old, current=flags))
    ids = task["ids"]
    pending = {c: v for c, v in combined.items() if v["issue"] == "uncertain"}
    warnings = {}
    semantic = {}
    if ids:
        repair = dst / "repair"
        semantic, warnings = repair_unit(src, report, task, repair)
        remaining, extra = audit(repair, dst / "recheck")
        pending.update(remaining)
        rows += extra
    write(
        dst / "result.json",
        {
            "registered": False,
            "stage": "manual-review",
            "repairIds": ids,
            "astraOutstanding": pending,
            "repairWarnings": warnings,
            "repairSemantic": semantic,
            "initialWarnings": {
                k: v["warnings"] for k, v in report["checks"].items() if v["warnings"]
            },
            "requests": len(rows),
            "tokens": sum(
                r["usage"]["input_tokens"] + r["usage"]["output_tokens"] for r in rows
            ),
            "receipts": [r["key"] for r in rows],
        },
    )
    print(read(dst / "result.json"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path, help="ID list or ready batch directory")
    cli.add_argument("--limit", type=int)
    cli.add_argument(
        "--collect", action="store_true", help="collect ready SMB run to T5 first"
    )
    cli.add_argument(
        "--previous", type=Path, help="include earlier production flags for this batch"
    )
    cli.add_argument(
        "--queue", action="store_true", help="use the queue even for 10 or fewer IDs"
    )
    cli.add_argument(
        "--plan-only", action="store_true", help="preview queue without model calls"
    )
    cli.add_argument(
        "--status", action="store_true", help="show saved queue progress only"
    )
    cli.add_argument(
        "--release",
        action="append",
        default=[],
        metavar="CATEGORY",
        help="resume a blocked category after fixing it",
    )
    cli.add_argument(
        "--retry-failed",
        action="store_true",
        help="retry isolated failed tasks only once",
    )
    args = cli.parse_args()
    queued = (
        args.queue or args.plan_only or args.status or args.release or args.retry_failed
    )
    if (
        sum(map(bool, [args.plan_only, args.status, args.release or args.retry_failed]))
        > 1
    ):
        cli.error("Plan, status and recovery are separate modes")
    ids = None
    if args.run.is_file():
        if args.collect or args.previous or (args.limit is not None and args.limit < 1):
            cli.error("ID lists accept only a positive --limit")
        ids = batch.parse_ids(args.run)[: args.limit]
        if queued or len(ids) > 10:
            import uo_queue

            return uo_queue.dispatch(ids, args)
        pending = set(batch.inventory()[2]["ids"])
        if not ids or set(ids) - pending:
            cli.error(
                f"Empty or outside unfinished inventory: {sorted(set(ids) - pending)}"
            )
        tag = hashlib.sha256(",".join(ids).encode()).hexdigest()[:10]
        root = ensure_art_dir(batch.OUT / f"{ids[0]}-{ids[-1]}-{tag}-production")
    else:
        if queued or args.limit or not (args.run / "status.json").is_file():
            cli.error("Expected an ID file or a ready batch")
        root = collect(args.run, 0) if args.collect else args.run.absolute()
    dst = ensure_art_dir(root / "production")
    with (dst / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if ids:
            from uo_workstation import run

            status = root / "status.json"
            if not status.is_file() or read(status)["stage"] != "ready":
                run(ids, root, remote=True)
            if read(status)["ids"] != ids:
                raise ValueError("Batch ID mismatch")
        print(dst, flush=True)
        process(root, dst, args.previous)


if __name__ == "__main__":
    main()
