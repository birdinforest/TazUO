"""PC26 batch entry. Runs without a Mac process or interactive model supervision."""

import argparse
import hashlib
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import uo_comfy_ids as batch
import uo_semantic as vision


def plan_retries(source, report):
    changes = {}
    color = {}
    for code, item in report["items"].items():
        issues = item.get("fidelity", {}).get("colorIssues", [])
        if issues:
            color[item.get("group") or code] = issues[0]
    for key, g in {**report["groups"], **report["items"]}.items():
        if g.get("group") or (key not in color and g["semantic"] != "revise"):
            continue
        detail = batch.read(source / "jobs" / key / "detail.json")
        count = len(detail["attempts"])
        kind = next(
            (
                k
                for k in ["identity", "structure", "material"]
                if g["comparison"][k] == "mismatch"
            ),
            None,
        )
        if not kind:
            if g["comparison"].get("color") == "mismatch":
                kind = "darkening"
            elif g["comparison"].get("contour") == "mismatch":
                kind = "jaggies"
        kind = color.get(key, kind)
        if kind and count < 3:
            changes[key] = {"reason": kind, "attempt": count + 1}
    return changes


def run(ids, root, *, remote=False):
    if not remote:
        batch.ENGINE = HERE.parent
        batch.OUT = HERE / "cache"
        batch.OUT.mkdir(exist_ok=True)
        batch.URL = "http://127.0.0.1:8188"
    root.mkdir(parents=True, exist_ok=True)
    state = {
        "host": platform.node(),
        "ids": ids,
        "registered": False,
        "start": time.time(),
    }
    previous = root / "status.json"
    if previous.exists() and batch.read(previous)["ids"] != ids:
        raise ValueError("Refusing mixed batches")

    def progress(stage):
        state.update(stage=stage, elapsedSeconds=round(time.time() - state["start"], 2))
        batch.write(previous, state)

    try:
        progress("extract-generate-check")
        folder = root / "sprites"
        if batch.run(ids, None, None, folder, False, "windows"):
            raise RuntimeError("Incomplete generation. See sprites/report.json")
        progress("semantic")
        if vision.run_semantic(folder, ids, batch.URL, workstation=True):
            raise RuntimeError("Incomplete semantic inspection")
        sem = root / "sprites-semantic-windows-v3"
        original = batch.read(sem / "report.json")
        if not (root / "retry-plan.json").exists():
            changes = plan_retries(folder, original)
            batch.write(root / "first-verdict.json", original)
            batch.write(root / "retry-plan.json", changes)
        else:
            changes = batch.read(root / "retry-plan.json")
        if changes and not (root / "repair-complete.json").exists():
            progress("repair")
            for key, row in changes.items():
                batch.write(folder / "jobs" / key / "retry.json", row)
            if batch.run(
                ids, None, None, folder, False, "windows"
            ) or vision.run_semantic(folder, ids, batch.URL, workstation=True):
                raise RuntimeError("Repair failed")
            batch.write(root / "repair-complete.json", changes)
        progress("sheets")
        from uo_sheets import build

        build(root)
        progress("ready")
    except Exception as exc:
        state["error"] = str(exc)[:400]
        progress("failed")
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ids", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    selected = batch.parse_ids(args.ids)
    pending = set(batch.parse_ids(HERE / "unfinished.txt"))
    if not selected or set(selected) - pending:
        parser.error("Empty list or non-pending IDs")
    key = hashlib.sha256(",".join(selected).encode()).hexdigest()[:10]
    dst = args.out or HERE / "runs" / key
    run(selected, dst)
