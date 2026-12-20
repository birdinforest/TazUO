"""Single-variable C trials. Fixed four Euler evaluations, frozen first inputs and judges."""
import argparse
import copy
import random
import shutil
from statistics import mean
from PIL import Image
import uo_blind_trial as base
from uo_blind_trial import SOURCE, batch, edit, read, write, ensure_art_dir, astra

ROOT = batch.OUT / "blind-eed38abf-strength-v1"
STEPS = {"50": 8, "67": 6, "80": 5, "100": 4}


def prepare(root, arms):
    ensure_art_dir(root)
    q = read(SOURCE / "queue.json")
    path = root / "protocol.json"
    if not path.exists():
        rng = random.SystemRandom()
        order = q["ids"][:]
        rng.shuffle(order)
        shifts = [j % len(arms) for j in range(len(order))]
        rng.shuffle(shifts)
        perm = list(arms)
        rng.shuffle(perm)
        mapping = {
            c: [perm[(i + j) % len(arms)] for i in range(len(arms))]
            for j, c in zip(shifts, order)
        }
        write(
            path,
            dict(
                source=SOURCE.name,
                refs=astra.REFERENCES,
                arms=list(arms),
                order=order,
                mapping=mapping,
                schedule=STEPS,
                rule="First draw only. Max clear, then fewer identity/structure/projection defects, more style matches, higher mean IoU. No production switch.",
            ),
        )
    plan = read(path)
    assert (
        plan["arms"] == list(arms)
        and plan["refs"] == astra.REFERENCES
        and plan["schedule"] == STEPS
    )
    return q, plan


def generate(root, arms, winner=None, materials=None):
    if materials is not None or "special" in arms:
        raise ValueError("Unapproved material references are disabled")
    q, plan = prepare(root, arms)
    engine, _, evaluator = batch.engine()
    for code in q["ids"]:
        first = base.ROOT / "C" / code
        m = read(first / "metrics.json")
        src = SOURCE / q["units"][code]["source"] / "sprites/input" / (code + ".png")
        assert m["original"] == edit.sha(src)
        original = Image.open(src).convert("RGBA")
        for arm in arms:
            dest = root / arm / code
            dest.mkdir(parents=True, exist_ok=True)
            if (not winner and arm == "67") or winner:
                previous = ROOT / winner / code if winner else first
                old = read(previous / "metrics.json")
                for k, h in old["files"].items():
                    f = previous / (k + ".png")
                    assert edit.sha(f) == h
                    shutil.copyfile(f, dest / f.name)
                write(dest / "metrics.json", old)
                continue
            cfg = copy.deepcopy(m["settings"])
            info = cfg["visualEdit"]
            info["scheduleSteps"] = STEPS[winner or arm]
            assert len(info["references"]) == 4
            for f, h in info["references"].items():
                if edit.sha(edit.SAMPLES / f) != h:
                    raise ValueError(f)
            patch = original.crop(cfg["box"])
            stage = dest / "attempt-1"
            print(code, arm, flush=True)
            batch.generate(
                engine,
                patch,
                m["name"],
                stage,
                batch.material_for(m["name"]),
                False,
                cfg,
            )
            g = read(stage / "workflow.json")
            ref = read(batch.OUT / m["stage"] / "workflow.json")
            assert all(g[k] == ref[k] for k in ("8", "56", "30", "58", "54"))
            assert g["75"]["inputs"]["steps"] == info["scheduleSteps"]
            assert (
                g.get("76", {}).get("inputs", {}).get("step", 0)
                == info["scheduleSteps"] - 4
            )
            assert "16" not in g and g["77"]["inputs"]["noise_seed"] == cfg["seed"]
            batch.restore_patch(dest, stage, original, patch, cfg["box"])
            scores = batch.evaluate(
                evaluator, src, dest / "albedo.png", dest / "overlay.png"
            )
            details = batch.detail.inspect(
                patch,
                Image.open(stage / "master.png"),
                Image.open(stage / "albedo.png"),
                m["name"],
            )
            batch.detail.check_edge(patch, Image.open(stage / "albedo.png"))
            write(
                dest / "metrics.json",
                dict(
                    scores=scores,
                    details=details,
                    settings=cfg,
                    name=m["name"],
                    original=m["original"],
                    files={k: edit.sha(dest / (k + ".png")) for k in edit.MAPS},
                    stage=str(stage.relative_to(batch.OUT)),
                    promptId=read(stage / "receipt.json")["prompt_id"],
                ),
            )


def judge(root, arms):
    result = base.blind(root, arms, prepare(root, arms))
    totals = {}
    for a, rows in result.items():
        assert len(rows) == 10
        totals[a] = dict(
            clear=sum(r["passed"] for r in rows.values()),
            style=sum(r["style"] == "match" for r in rows.values()),
            structure=sum(
                r["issue"] in ("identity", "structure", "projection")
                for r in rows.values()
            ),
            iou=round(
                mean(read(root / a / c / "metrics.json")["scores"]["iou"] for c in rows)
                * 100,
                3,
            ),
        )
    choice = max(
        arms,
        key=lambda k: (
            totals[k]["clear"],
            -totals[k]["structure"],
            totals[k]["style"],
            totals[k]["iou"],
        ),
    )
    write(root / "summary.json", dict(winner=choice, totals=totals))
    print(choice, totals, flush=True)


MATERIAL_ROOT = batch.OUT / "blind-eed38abf-material-v1"
TYPES = {
    "09A9": ["wood"],
    "0B58": ["wood"],
    "0B59": ["wood"],
    "0B5A": ["wood", "wicker"],
    "0B5C": ["wood", "wicker"],
    "0BD2": [],
    "1019": ["wood"],
    "1046": ["burlap"],
    "104C": ["wood"],
    "1097": ["wood"],
}


def material_trial():
    raise SystemExit("本次材质实验已封存，木凳 0B2D 已撤下。请使用 uo_strength_report.py 查看旧结果。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--materials",
        action="store_true",
        help="Retired material trial (report only)",
    )
    args = parser.parse_args()
    if args.materials:
        material_trial()
    else:
        generate(ROOT, list(STEPS))
        judge(ROOT, list(STEPS))
