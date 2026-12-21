"""Durable serial production queue. One work unit is a single sprite or a whole assembly."""

import fcntl
import hashlib
import json
from collections import Counter

import requests
import uo_reference_edit as visual
import uo_checkpoint
import uo_patrol
import uo_rework_gate as gate
import uo_comfy_ids as batch
import uo_workstation
from art_storage import ensure_art_dir
from uo_comfy_ids import read
from uo_production import audit_many, freeze, plan, repair_unit, verify_assets

POLICY = {"pilot": 10, "batch": 20, "streak": 3, "defectPercent": 30}
SEMANTIC = "sprites-semantic-windows-v3/report.json"


def category(name, group):
    name = " ".join(name.lower().split())
    material = batch.material_for(name)
    if "leather" in name:
        material = "leather"
    elif material == "detail":
        material = name.replace(" ", "-") or "unknown"
    return material + ("-assembly" if group else "")


def schedule(ids, rows):
    family = {c: group for group in batch.FAMILIES for c in group}
    selected = set(ids)
    units = {}
    seen = set()
    for c in ids:
        if c in seen:
            continue
        members = family.get(c, [c])
        missing = sorted(set(members) - selected)
        codes = [x for x in members if x in selected]
        seen.update(codes)
        key = "-".join(codes)
        unit = {
            "ids": codes,
            "category": category(rows[c]["name"], len(members) > 1),
            "stage": "waiting",
        }
        if missing:
            unit.update(stage="incomplete", missing=missing)
        units[key] = unit
    # Keep the pilot representative of input order. Cluster the remaining units.
    pilot, rest = [], []
    count = 0
    for key, u in units.items():
        if count < POLICY["pilot"]:
            pilot.append(key)
            if u["stage"] == "waiting":
                count += len(u["ids"])
        else:
            rest.append(key)
    order = pilot + sorted(rest, key=lambda k: units[k]["category"])
    return {
        "version": 1,
        "ids": ids,
        "policy": POLICY,
        "units": {k: units[k] for k in order},
        "waves": [],
        "blocked": {},
        "streaks": {},
        "registered": False,
    }


def select(state):
    limit = POLICY["batch" if state["waves"] else "pilot"]
    chosen = []
    size = 0
    for key, u in state["units"].items():
        if (
            u["stage"] not in ("waiting", "retry-repair")
            or u["category"] in state["blocked"]
        ):
            continue
        chosen.append(key)
        size += len(u["ids"])
        if size >= limit:
            break
    return chosen


def summary(state):
    counts = Counter()
    outstanding = {}
    warnings = []
    unresolved = []
    isolated = []
    revised = 0
    for key, u in state["units"].items():
        stage = u["stage"]
        if stage in ("waiting", "retry-repair") and u["category"] in state["blocked"]:
            stage = "held"
        counts[stage] += len(u["ids"])
        if stage in ("manual-review", "repair-failed"):
            revised += len(u.get("revised", {}))
            unresolved.extend(u["outstanding"])
            if u.get("quarantined"):
                isolated.extend(u["ids"])
            for code, item in u.get("revised", u["original"]).items():
                if item["warnings"] or item["semantic"] != "candidate":
                    warnings.append(code)
        if stage == "repair-failed":
            outstanding[key] = u["failureReason"]
        if stage in ("failed", "incomplete", "held"):
            outstanding[key] = u.get("error") or u.get("missing") or u["category"]
    return {
        "items": len(state["ids"]),
        "active": state["waves"][-1].get("active") if state["waves"] else None,
        "counts": dict(counts),
        "blocked": state["blocked"],
        "exceptions": outstanding,
        "localReview": warnings,
        "astraOutstanding": unresolved,
        "quarantined": isolated,
        "repaired": revised,
        "phase": state["waves"][-1].get("phase", "planned")
        if state["waves"]
        else "planned",
        "batches": len(state["waves"]),
        "requests": sum(w.get("requests", 0) for w in state["waves"]),
        "tokens": sum(w.get("tokens", 0) for w in state["waves"]),
        "registered": False,
    }


def checkpoint(root, state):
    state["summary"] = summary(state)
    uo_checkpoint.persist(root, state)


def recover(state, release, retry):
    if (release or retry) and state["waves"] and state["waves"][-1]["phase"] != "done":
        raise ValueError("Resume interrupted wave before recovery options")
    for cat in release:
        if cat not in state["blocked"]:
            raise ValueError("Not blocked: " + cat)
        del state["blocked"][cat]
        state["streaks"].pop(cat, None)
    if retry:
        for u in state["units"].values():
            if u["stage"] == "failed" and u["category"] not in state["blocked"]:
                u["stage"] = "retry-repair" if u["failedAt"] == "repair" else "waiting"
                u.setdefault("history", []).append(
                    {"error": u.pop("error"), "wave": u["wave"], "stage": u["failedAt"]}
                )
                u.pop("revised" if u.pop("failedAt") == "repair" else "original", None)


def sample(root, u, repair):
    """Validate each checkpoint before inclusion in a shared sheet."""
    report = read(root / "sprites/report.json")
    if report["ids"] != u["ids"]:
        raise ValueError("Wrong unit")
    verify_assets(root)
    semantic = read(root / SEMANTIC)
    if semantic["errors"] or set(semantic["items"]) != set(u["ids"]):
        raise ValueError("Incomplete local inspection")
    result = {}
    for c, row in report["checks"].items():
        item = semantic["items"][c]
        result[c] = {
            "color": row.get("color"),
            "warnings": row["warnings"],
            "semantic": item["action"],
            "status": row["status"],
            "sha256": row["sha256"],
            "source": hashlib.sha256(
                (root / "sprites/input" / (c + ".png")).read_bytes()
            ).hexdigest(),
        }
    if any(
        v["source"] != semantic["items"][k]["original"]
        or v["sha256"] != semantic["items"][k]["candidate"]
        for k, v in result.items()
    ):
        raise ValueError("Semantic verdict refers to another image")
    field = "revised" if repair else "original"
    if field in u and u[field] != result:
        raise ValueError("Changed checkpoint " + field)
    u[field] = result
    return read(root / "sprites/windows-extraction.json")["snapshot"]


def produce(base, u, repair):
    original = base / u["source"]
    if repair:
        src = original / "sprites"
        report = read(src / "report.json")
        task = plan(report, u.get("nextFlags", u["flags"]))
        if set(task["ids"]) != set(u["ids"]):
            raise ValueError("Partial assembly repair")
        root = base / u["repair"]
        if u.get("visualEdit"):
            previous = base / u["trials"][-1]["folder"] / "sprites"
            (root / "sprites").mkdir(parents=True, exist_ok=True)
            freeze(root / "sprites/visual-edit.json", dict(version=u["visualEdit"], previous=str(previous.relative_to(batch.OUT))))
        repair_unit(src, report, task, root)
    else:
        root = original
        if u.get("visualEdit"):
            (root / "sprites").mkdir(parents=True, exist_ok=True)
            freeze(root / "sprites/visual-edit.json", dict(version=u["visualEdit"]))
        if u.get("reviewer"):
            folder = root / "sprites"
            folder.mkdir(parents=True, exist_ok=True)
            freeze(folder / "reviewer.json", u["reviewer"])
        status = root / "status.json"
        if not status.exists() or read(status)["stage"] != "ready":
            uo_workstation.run(u["ids"], root, remote=True)
        if read(status)["ids"] != u["ids"] or read(status)["registered"]:
            raise ValueError("Wrong or registered unit")
    return sample(root, u, repair)


def defect(u):
    if u["stage"] == "repair-failed":
        return next(iter(u["outstanding"].values()))["issue"]
    if u["stage"] == "failed":
        return "execution"
    for c, item in u.get("revised", {}).items():
        if item["status"] == "needs-revision":
            return "seam"
        if item["semantic"] == "revise":
            return "semantic"
    for c, item in u["original"].items():
        if item["status"] == "needs-revision":
            return "seam"
        issue = u.get("flags", {}).get(c, {}).get("issue")
        if issue and issue != "uncertain":
            return issue
        if item["semantic"] == "revise":
            return "semantic"
    return None


def monitor(state, wave):
    affected = set()
    bad = 0
    for key in wave["keys"]:
        u = state["units"][key]
        cat = u["category"]
        reason = defect(u)
        if reason:
            affected.add(cat)
            bad += len(u["ids"])
        previous = state["streaks"].get(cat, {})
        count = (
            1 + previous.get("count", 0)
            if reason and previous.get("reason") == reason
            else int(bool(reason))
        )
        state["streaks"][cat] = {"reason": reason, "count": count}
        if count >= POLICY["streak"]:
            state["blocked"][cat] = f"{count} consecutive {reason}"
    total = sum(len(state["units"][k]["ids"]) for k in wave["keys"])
    wave.update(defective=bad, items=total, defectRate=bad / total)
    if bad * 100 >= POLICY["defectPercent"] * total:
        for cat in affected:
            state["blocked"].setdefault(
                cat, f"batch {wave['number']} defects {bad}/{total}"
            )
    wave["blockedAfter"] = dict(state["blocked"])


def isolate(u, repair, exc):
    u.update(
        stage="failed",
        failedAt="repair" if repair else "generate",
        error=str(exc)[:500],
    )


def perform(root, state, wave, repair):
    stage = "needs-repair" if repair else "waiting"
    for key in wave["keys"]:
        u = state["units"][key]
        if u["stage"] != stage:
            continue
        if not repair and u["category"] in state["blocked"]:
            continue
        path = f"batch-{wave['number']:04d}/units/{key}"
        suffix = "/repair-2" if wave.get("round") == 2 or u.get("retrySecond") else "/repair"
        u["repair" if repair else "source"] = path + (suffix if repair else "")
        wave["active"] = key
        checkpoint(root, state)
        try:
            snapshot = produce(root, u, repair)
        except (requests.RequestException, TimeoutError):
            raise
        except (
            ValueError,
            RuntimeError,
            KeyError,
            IndexError,
            FileNotFoundError,
        ) as exc:
            isolate(u, repair, exc)
        else:
            if state.setdefault("snapshot", snapshot) != snapshot:
                raise RuntimeError(
                    "Windows MUL snapshot changed. Restore it before continuing."
                )
            u["stage"] = "repaired" if repair else "generated"
        if not repair:
            cat = u["category"]
            # Stop repeated local failures immediately, before the next GPU submission.
            reason = defect(u)
            local = wave.setdefault("local", {}).setdefault(cat, {})
            n = (
                local.get("count", 0) + 1
                if reason and reason == local.get("reason")
                else int(bool(reason))
            )
            local.update(reason=reason, count=n)
            if n >= POLICY["streak"]:
                state["blocked"][cat] = f"{n} consecutive {reason}"
        wave.pop("active", None)
        checkpoint(root, state)
    if not repair:
        wave["keys"] = [
            key for key in wave["keys"] if state["units"][key]["stage"] != "waiting"
        ]


def evaluate_trial(folder, checks, flags):
    report = read(folder / "sprites/report.json")["checks"]
    values = []
    for row in report.values():
        audit = row.get("detail")
        if audit:
            metrics = audit["attempts"][audit["selected"] - 1]["measurements"]
            values.append(metrics["paint"]["texture"])
    hard = sum(f["issue"] != "uncertain" for f in flags.values())
    style = sum(f.get("style") == "mismatch" or f["issue"] == "style" for f in flags.values())
    technical = sum(c["status"] == "needs-revision" for c in checks.values())
    return dict(hard=hard, style=style, technical=technical,
                texture=min(values) if values else None, uncertain=len(flags) - hard)


def choose(trials):
    # Surface contrast is a tie breaker, never a substitute for fidelity.
    def rank(t):
        q = t["quality"]
        return (q["technical"], q["hard"], q["style"], q["uncertain"], -(q["texture"] or 0))
    return min(trials, key=rank)


def inspect(root, state, wave, repair):
    stage = "repaired" if repair else "generated"
    units = [
        state["units"][k] for k in wave["keys"] if state["units"][k]["stage"] == stage
    ]
    if not units:
        return
    stage_dir = "recheck-2" if wave.get("round") == 2 else "recheck"
    dest = root / f"batch-{wave['number']:04d}" / (stage_dir if repair else "initial")
    roots = []
    reviewed = []
    proof = {}
    for u in units:
        folder = root / u["repair" if repair else "source"]
        try:
            snapshot = sample(folder, u, repair)
            if u.get("visualEdit") == visual.VERSION:
                proof.update(gate.evidence(root, u, folder))
        except (ValueError, KeyError, FileNotFoundError) as exc:
            # Never reshuffle an already billed sheet on resume.
            if any((dest / "receipts").glob("*.json")):
                raise
            isolate(u, repair, exc)
            checkpoint(root, state)
            continue
        if snapshot != state["snapshot"]:
            raise ValueError("Changed source snapshot")
        roots.append(folder)
        reviewed.append(u)
    if not roots:
        return
    flags, receipts = audit_many(roots, dest, proof)
    wave["requests"] += len(receipts)
    wave["tokens"] += sum(
        r["usage"]["input_tokens"] + r["usage"]["output_tokens"] for r in receipts
    )
    for u in reviewed:
        current = {c: flags[c] for c in u["ids"] if c in flags}
        strict = u.get("visualEdit") == visual.VERSION
        if strict:
            gate.enforce(u, u["revised" if repair else "original"], current, proof, receipts)
            flags.update(current)
        if not repair:
            u["flags"] = current
        folder = u["repair" if repair else "source"]
        checks = u["revised" if repair else "original"]
        trials = u.setdefault("trials", [])
        quality = evaluate_trial(root / folder, checks, current)
        trials.append(dict(folder=folder, checks=checks, quality=quality, flags=current))
        if quality["hard"] and len(trials) < 3:
            u.update(stage="needs-repair", nextFlags=current)
            if repair:
                u.pop("revised", None)
            continue
        if strict:
            # Only the current, explicitly verified version can go to the reviewer.
            u.update(selected=folder, outstanding=current, quarantined=bool(quality["hard"]))
            if quality["hard"]:
                reason = " · ".join(c + " " + f["reason"] for c,f in current.items())
                u.update(stage="repair-failed", acceptance="failed", failureReason=reason)
            else:
                u.update(stage="manual-review", acceptance="verified")
            continue
        best = choose(trials)
        q = best["quality"]
        u.update(stage="manual-review", outstanding=best["flags"], selected=best["folder"],
                 quarantined=bool(q["hard"] or q["technical"] or q["style"]))
        if best["folder"] == u["source"]:
            u.pop("revised", None)
        else:
            u.update(repair=best["folder"], revised=best["checks"])


    if dest.is_dir():
        batch.write(dest / "combined-flags.json", flags)
        gate.report(dest, proof, receipts, flags)


def execute(root, state):
    while True:
        waves = state["waves"]
        if not waves or waves[-1]["phase"] == "done":
            keys = select(state)
            if not keys:
                break
            wave = {
                "number": len(waves) + 1,
                "keys": keys,
                "phase": "generate",
                "tokens": 0,
                "requests": 0,
            }
            waves.append(wave)
            for key in keys:
                u = state["units"][key]
                u["wave"] = wave["number"]
                if u["stage"] == "retry-repair":
                    if len(u.get("trials", [])) >= 2:
                        u["retrySecond"] = True
                    u["stage"] = "needs-repair"
            checkpoint(root, state)
        wave = waves[-1]
        print("Batch", wave["number"], wave["phase"], wave["keys"], flush=True)
        for phase, operation, repair, next_phase in (
            ("generate", perform, False, "initial"),
            ("initial", inspect, False, "repair"),
            ("repair", perform, True, "recheck"),
            ("recheck", inspect, True, "done"),
        ):
            if wave["phase"] != phase:
                continue
            operation(root, state, wave, repair)
            if next_phase == "done" and any(state["units"][k]["stage"] == "needs-repair" for k in wave["keys"]):
                wave.update(phase="repair", round=2)
                checkpoint(root, state)
                break
            if next_phase == "done":
                monitor(state, wave)
            wave["phase"] = next_phase
            checkpoint(root, state)
        print(json.dumps(state["summary"], ensure_ascii=False), flush=True)


def dispatch(ids, args):
    tag = hashlib.sha256(",".join(ids).encode()).hexdigest()[:16]
    pointer = batch.OUT / (".review-queue-" + tag + ".json")
    notes = getattr(args, "reviewer", {})
    if (args.status or args.retry_failed or args.release) and pointer.exists():
        saved = read(pointer)
        notes = saved["notes"]
        tag = saved["queue"].removeprefix("queue-")
        if len(tag) != 16 or any(ch not in "0123456789abcdef" for ch in tag):
            raise ValueError("Invalid queue pointer")
    elif notes or getattr(args, "visual_edit", False):
        tag = hashlib.sha256(json.dumps([ids, notes, visual.VERSION if getattr(args, "visual_edit", False) else "style-lock-v2"], sort_keys=True).encode()).hexdigest()[:16]
    root = batch.OUT / ("queue-" + tag)
    path = root / "queue.json"
    if (args.status or args.retry_failed or args.release) and not path.exists():
        raise ValueError("No queue at " + str(path))
    if args.status:
        print(
            json.dumps(
                {"path": str(path), **read(path)["summary"]},
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    _, rows, audit = batch.inventory()
    if not ids or set(ids) - set(rows):
        raise ValueError("Empty or outside inventory")
    if (args.plan_only or not path.exists()) and set(ids) - set(audit["ids"]):
        raise ValueError("Outside unfinished inventory")
    state = schedule(ids, rows)
    for unit in state["units"].values():
        if getattr(args, "visual_edit", False):
            unit["visualEdit"] = visual.VERSION
        selected = {c: notes[c] for c in unit["ids"] if c in notes}
        if selected:
            unit["reviewer"] = selected
    if args.plan_only:
        while keys := select(state):
            state["waves"].append(
                {
                    "keys": keys,
                    "items": sum(len(state["units"][k]["ids"]) for k in keys),
                }
            )
            for k in keys:
                state["units"][k]["stage"] = "planned"
        print(
            json.dumps(
                {
                    "root": str(root),
                    "batches": state["waves"],
                    "summary": summary(state),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    ensure_art_dir(root)
    with (batch.OUT / ".production-queue.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        freeze(root / "plan.json", state)
        if notes or pointer.exists() or getattr(args, "visual_edit", False):
            batch.write(pointer, dict(notes=notes, queue=root.name))
        state = uo_checkpoint.load(root, state) or state
        recover(state, args.release, args.retry_failed)
        # Some finished units may already have been registered between launches.
        active = {
            c
            for u in state["units"].values()
            if u["stage"] not in ("manual-review", "repair-failed", "incomplete", "failed")
            for c in u["ids"]
        }
        if active - set(audit["ids"]):
            raise ValueError(
                "No longer pending: " + str(sorted(active - set(audit["ids"])))
            )
        checkpoint(root, state)
        print(path, flush=True)
        uo_patrol.track(root)
        try:
            execute(root, state)
        except (Exception, KeyboardInterrupt) as exc:
            saved = read(path)
            saved["summary"]["paused"] = type(exc).__name__ + " " + str(exc)[:300]
            uo_checkpoint.persist(root, saved)
            raise
        print(json.dumps(state["summary"], ensure_ascii=False, indent=2))
        if getattr(args, "publish", False):
            import uo_pc15
            uo_pc15.publish(root)
        uo_patrol.track(root, finished=True)
        if state["summary"]["exceptions"]:
            raise SystemExit(2)
