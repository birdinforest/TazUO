"""Process ID lists in resumable batches, or review a ready batch. ID queues allow two targeted Astra repair rounds."""

import argparse
import fcntl
import hashlib
import re
from pathlib import Path

import uo_comfy_ids as batch
from art_storage import ensure_art_dir
from uo_astra_review import WORKFLOW, review, validate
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


def surface_flags(report):
    """Keep local texture evidence distinct from the signed-off visual response."""
    flags = {}
    for code, row in report["checks"].items():
        color = row.get("color", {})
        if color.get("colorIssues"):
            flags[code] = {
                "issue": "material", "colorIssues": color["colorIssues"],
                "reason": "颜色超限 · " + batch.detail.color_label(color),
                "repair": "Match original local hues, brightness and color intensity on each surface, preserving texture and neutral areas.",
                "region": [0,0,100,100],
            }
            continue
        audit = row.get("detail")
        if not audit:
            continue
        selected = audit["attempts"][audit["selected"] - 1]
        defects = set(selected["measurements"].get("issues", []))
        dark, steps = not color and "darkening" in defects, "jaggies" in defects
        if dark or steps:
            flags[code] = {
                "issue": "material" if dark else "detail",
                "reason": "，".join(s for s in [
                    "成品明显变暗，保留原色和纹理" if dark else "",
                    "曲线或斜边出现阶梯，请复核边缘和真实缺口" if steps else ""] if s),
                "repair": " ".join(s for s in [
                    "Restore original hue and brightness while retaining grain." if dark else "",
                    "Smooth stepped outer curves and diagonals, preserve joints and openings." if steps else ""] if s)
            }
            continue
        if row.get("objectName", row.get("name", "")).lower() not in batch.detail.SURFACES:
            continue
        if selected["settings"].get("profile") != "reference-v1":
            continue  # Existing queues retain their original review policy.
        metrics = selected["measurements"]
        if "texture" in metrics["issues"]:
            value = metrics["paint"]["texture"]
            flags[code] = {
                "issue": "detail" if value < 0.18 else "uncertain",
                "reason": f"本地纹理预警，母图有效纹理块占比 {value:.1%}，请核对材质细节",
            }
    return flags


def audit_many(roots, out, proof=None):
    for root in roots:
        verify_assets(root)
    sheets = compact_many(roots, out, proof)
    if proof:
        freeze(out / "correction-goals.json", {c: {k:v for k,v in row.items() if k!="before"}
                                               for c,row in proof.items()})
    targets = {}
    for root in roots:
        for source in (root / "sprites/jobs").glob("*/astra.json"):
            targets.update(read(source))
        notes = root / "sprites/reviewer.json"
        if notes.exists():
            for code, item in read(notes).items():
                targets.setdefault(code, {})["requestedVisualChanges"] = item["note"]
    if targets:
        freeze(out / "repair-targets.json", targets)
    rows = review(sheets, "grid", out / "receipts")
    flags = {c: v for row in rows for c, v in row["flags"].items()}
    write(out / "production-flags.json", flags)
    local = {}
    for root in roots:
        local.update(surface_flags(read(root / "sprites/report.json")))
    if local:
        write(out / "surface-flags.json", local)
        for code, item in local.items():
            if code not in flags or flags[code]["issue"] == "uncertain":
                flags[code] = item
            elif item.get("colorIssues"):
                # Keep the signed visual receipt intact. Palette is independent of the visual repair.
                old = flags[code]
                flags[code] = dict(old, colorIssues=item["colorIssues"],
                                   reason=old["reason"]+" · "+item["reason"],
                                   repair=old.get("repair") or item["repair"],
                                   region=[0,0,100,100])
    write(out / "combined-flags.json", flags)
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
    if (src / "reviewer.json").exists():
        folder.mkdir(parents=True, exist_ok=True)
        freeze(folder / "reviewer.json", {c: v for c, v in read(src / "reviewer.json").items() if c in ids})
    for key, feedback in task["jobs"].items():
        job = folder / "jobs" / key
        job.mkdir(parents=True, exist_ok=True)
        freeze(job / "astra.json", feedback)
        if repair.name == "repair-2":
            freeze(job / "second-round.json", {"round": 2})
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
        # Current queues measure decoded visible pixels, retry and publish failed
        # evidence. Legacy direct runs still fail here on an unchanged result.
        marker = folder / "visual-edit.json"
        from uo_reference_edit import VERSION
        if (revised["checks"][c]["sha256"] == report["checks"][c]["sha256"]
                and not (marker.exists() and read(marker)["version"] == VERSION)):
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


def main(*, publish=False):
    cli = argparse.ArgumentParser(description=WORKFLOW["name"] + " · " + __doc__)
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
    cli.add_argument("--no-publish", action="store_true", help="keep this run local")
    args = cli.parse_args()
    args.publish = publish and not args.no_publish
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
        args.visual_edit = publish
        if not (args.status or args.retry_failed or args.release) and publish:
            import uo_pc15
            args.reviewer = uo_pc15.repair_notes(ids)
        if publish or queued or len(ids) > 10 or getattr(args, "reviewer", None):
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
        if args.publish:
            import uo_pc15
            uo_pc15.publish(root)


if __name__ == "__main__":
    main(publish=True)
