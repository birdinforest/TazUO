"""Local event gate for the Cindy pre-run hook. No network or model calls."""
import argparse
import fcntl
import json
import re
import time
import uuid

import uo_checkpoint as cp
from uo_patrol import STORE

LEASE = 3600


def classify(job, now):
    if job["finished"]:
        return "finished"
    if now - job["checkedAt"] > 900:
        return "patrol-stale"
    alerts = job["report"]["alerts"]
    if not isinstance(alerts, list):
        raise ValueError("Invalid alerts")
    if any(not a.startswith(("返工失败 ", "暂缓 ")) for a in alerts):
        return "critical"
    return None


def collect(store, state, now):
    for path in sorted(store.glob("queue-*.json")):
        if not re.fullmatch(r"queue-[a-f0-9]{16}", path.stem):
            continue
        try:
            job = json.loads(path.read_bytes())
            kind = classify(job, now)
            run = [job["pid"], job["started"]]
            report = job["report"]
        except cp.PROBLEMS:
            kind, run, report = "invalid-record", [], {}
        old = state.get(path.stem, {})
        if not kind:
            state.pop(path.stem, None)
        elif old.get("run") != run or old.get("kind") != kind:
            state[path.stem] = dict(queue=path.stem, run=run, kind=kind,
                                    id=uuid.uuid4().hex, observed=now, report=report)


def events(mode, ack=(), store=STORE, now=None):
    now = time.time() if now is None else now
    path = store / "delivery.json"
    with (store / ".delivery.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = json.loads(path.read_bytes()) if path.exists() else {}
        before = cp.encode(state)
        if mode == "claim":
            collect(store, state, now)
        result = []
        for event in state.values():
            if mode == "ack":
                if event["id"] in ack:
                    event["acknowledged"] = now
                    result.append(event["id"])
                continue
            if "acknowledged" in event:
                continue
            if mode == "claim":
                if now < event.get("until", 0):
                    continue
                event["until"] = now + LEASE
            result.append(event)
        if cp.encode(state) != before:
            cp.atomic(path, cp.encode(state))
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--claim", action="store_true")
    opts.add_argument("--ack", nargs="+")
    args = parser.parse_args()
    mode = "ack" if args.ack else "claim" if args.claim else "list"
    result = events(mode, args.ack)
    print(json.dumps(result, ensure_ascii=False))
    if args.ack and set(args.ack) != set(result):
        raise SystemExit("Unknown or superseded event")
