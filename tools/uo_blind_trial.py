"""Paired first-draw experiment. Never change production choices or register an asset."""
import copy
import json
import random
from pathlib import Path
from PIL import Image
import uo_astra_review as astra
import uo_comfy_ids as batch
import uo_reference_edit as edit
from uo_comfy_ids import read, write
from art_storage import ensure_art_dir

SOURCE = batch.OUT / "queue-eed38abf3ca5ea3a"
ROOT = batch.OUT / "blind-eed38abf-klein-v1"
ARMS = "ABC"


def prepare():
    ensure_art_dir(ROOT)
    queue = read(SOURCE / "queue.json")
    codes = queue["ids"]
    assert len(set(codes)) == len(codes) == 10
    path = ROOT / "protocol.json"
    if not path.exists():
        rng = random.SystemRandom()
        order = codes[:]
        rng.shuffle(order)
        shifts = [0, 1, 2] * 3 + [rng.randrange(3)]
        rng.shuffle(shifts)
        arms = list(ARMS)
        rng.shuffle(arms)
        mapping = {
            c: [arms[(i + j) % 3] for i in range(3)] for c, j in zip(order, shifts)
        }
        write(
            path,
            dict(
                source=SOURCE.name,
                order=order,
                mapping=mapping,
                refs=astra.REFERENCES,
                rule="all first attempts, one seed; change only input; require more clear passes and fewer style failures, no worse structural failures or geometry; confirm on new items before switching",
            ),
        )
    plan = read(path)
    if set(plan["order"]) != set(codes) or plan["refs"] != astra.REFERENCES:
        raise ValueError("Experiment changed")
    return queue, plan


def generate():
    queue, plan = prepare()
    engine, _, evaluator = batch.engine()
    for code in queue["ids"]:
        base = SOURCE / queue["units"][code]["source"] / "sprites"
        src = base / "input" / (code + ".png")
        original = Image.open(src).convert("RGBA")
        name = read(base / "input/metadata.json")[code]["name"]
        first = base / "jobs" / code / "attempt-1"
        settings = read(first / "analysis.json")["settings"]
        info = settings["visualEdit"]
        assert info["references"] == astra.REFERENCES
        for ref, expected in info["references"].items():
            if edit.sha(edit.SAMPLES / ref) != expected:
                raise ValueError(ref)
        patch = original.crop(settings["box"])
        for arm in ARMS:
            dest = ROOT / arm / code
            dest.mkdir(parents=True, exist_ok=True)
            cfg = copy.deepcopy(settings)
            cfg["visualEdit"] = dict(
                version=edit.VERSION, model=edit.MODEL, references=info["references"]
            )
            stage = dest / "attempt-1"
            if arm == "A" and "previous" not in info:
                stage = first
            else:
                if arm != "A":
                    cfg["visualEdit"]["directInput"] = {
                        "B": "native",
                        "C": "realesrgan",
                    }[arm]
                print(code, arm, flush=True)
                batch.generate(
                    engine, patch, name, stage, batch.material_for(name), False, cfg
                )
            graph = read(stage / "workflow.json")
            assert graph["56"]["inputs"]["text"].endswith(cfg["prompt"])
            assert graph["77"]["inputs"]["noise_seed"] == cfg["seed"]
            assert graph["58"]["inputs"]["pixels"] == ["50" if arm == "A" else "8", 0]
            assert ("16" in graph) == (arm == "A")
            rgba = batch.restore_patch(dest, stage, original, patch, cfg["box"])
            scores = batch.evaluate(
                evaluator, src, dest / "albedo.png", dest / "overlay.png"
            )
            details = batch.detail.inspect(
                patch,
                Image.open(stage / "master.png"),
                Image.open(stage / "albedo.png"),
                name,
            )
            batch.detail.check_edge(patch, Image.open(stage / "albedo.png"))
            write(
                dest / "metrics.json",
                dict(
                    scores=scores,
                    details=details,
                    settings=cfg,
                    name=name,
                    original=edit.sha(src),
                    files={k: edit.sha(dest / (k + ".png")) for k in edit.MAPS},
                    stage=str(stage.relative_to(batch.OUT)),
                    promptId=read(stage / "receipt.json")["prompt_id"],
                ),
            )
    print("30 ready", flush=True)


def blind(root=ROOT, arms=ARMS, prepared=None):
    import shutil
    from uo_sheets import make_card

    queue, plan = prepared or prepare()
    directory = root / "blind"
    directory.mkdir(exist_ok=True)
    ids = plan["order"]
    targets = SOURCE / "batch-0001/initial/repair-targets.json"
    if targets.exists():
        shutil.copyfile(targets, directory / targets.name)
    # Each item keeps the same position and caption in all three sessions.
    sheets = []
    for i in range(len(arms)):
        cards = {}
        for c in ids:
            src = SOURCE / queue["units"][c]["source"] / "sprites/input" / (c + ".png")
            dest = root / plan["mapping"][c][i] / c
            m = read(dest / "metrics.json")
            assert edit.sha(src) == m["original"]
            for k, h in m["files"].items():
                if edit.sha(dest / (k + ".png")) != h:
                    raise ValueError(c + " channel changed")
            cards[c] = make_card(
                src, dest / "albedo.png", c + "   " + m["name"], (256,480) if Image.open(src).height>90 else (208,216)
            )
        chunk = sorted(ids, key=lambda c: -cards[c].height)
        rows = []
        for code in chunk:
            card = cards[code]
            if not rows or sum(i.width for i in rows[-1]) + card.width > 1450:
                rows.append([])
            rows[-1].append(card)
        grid = Image.new(
            "RGB",
            (
                max(sum(i.width for i in r) for r in rows),
                sum(r[0].height for r in rows),
            ),
            "#18222a",
        )
        y = 0
        for row in rows:
            x = 0
            for card in row:
                grid.paste(card, (x, y))
                x += card.width
            y += row[0].height
        path = directory / f"sheet-{i+1}.png"
        grid.save(path)
        sheets.append(path)
    rows = []
    for path in sheets:
        row = astra.inspect_image(path, chunk, path.with_suffix(".json"))
        rows.append(row)
        print(path.name, row["usage"], flush=True)
    write(
        directory / "sealed.json",
        {p.stem: edit.sha(p.with_suffix(".json")) for p in sheets},
    )
    result = {a: {} for a in arms}
    for i, row in enumerate(rows):
        for item in row["checks"]:
            code = item["id"]
            arm = plan["mapping"][code][i]
            result[arm][code] = dict(item, passed=code not in row["flags"], sheet=i + 1)
    write(root / "results.json", result)
    return result


def report():
    from html import escape
    import statistics
    import shutil

    queue, plan = prepare()
    result = read(ROOT / "results.json")
    for stem, digest in read(ROOT / "blind/sealed.json").items():
        if edit.sha(ROOT / "blind" / (stem + ".json")) != digest:
            raise ValueError("Changed assessment")
    totals = {}
    for a, rows in result.items():
        scores = [read(ROOT / a / c / "metrics.json")["scores"] for c in rows]
        totals[a] = dict(
            clear=sum(r["passed"] for r in rows.values()),
            style=sum(r["style"] == "match" for r in rows.values()),
            structure=sum(
                r["issue"] in ("identity", "structure", "projection")
                for r in rows.values()
            ),
            iou=round(statistics.mean(s["iou"] for s in scores) * 100, 2),
            worst=round(min(s["iou"] for s in scores) * 100, 2),
        )
    write(ROOT / "summary.json", totals)
    page = [
        """<!doctype html><html lang="zh"><meta charset=utf-8><meta name="viewport" content="width=device-width,initial-scale=1">
<title>不列颠 · 三组盲评</title><style>
body{font:16px/1.6 system-ui;margin:20px auto;max-width:960px;background:#151d24;color:#e5edf2;padding:0 12px}a{color:#9ae3d6}
section{border-top:1px solid #556470;margin:25px 0}div{display:grid;grid-template-columns:repeat(4,1fr);gap:5px}
figure{margin:0;text-align:center}img{width:100%;height:215px;object-fit:contain;background:#414e59}figure:first-child img{image-rendering:pixelated}
summary{cursor:pointer}details{margin:7px 0}table{border-collapse:collapse;width:100%}th,td{padding:5px 2px;border-bottom:1px solid #556470;text-align:center}
@media(max-width:600px){div{grid-template-columns:repeat(2,1fr)}img{height:170px}table{font-size:13px}}</style>
<h1>不列颠 · 三组盲评</h1>
<p>10 件同源物品，每组每件只取第一次结果。A 使用 Z-Image 底稿，B 使用原图近邻放大，C 使用 RealESRGAN 超分。三组均使用 Klein 和四张参考图，保持采样、文字和五通道处理一致。</p>
<p>三张混排图分别独立审阅。自动初筛要求风格符合且无明确问题或疑点。结构列只数主问题为身份、结构或投影的物品。轮廓 IoU 受原图透明度约束。此页仅供比较，不改变审核卡或游戏登记。</p>
<table><tr><th>组</th><th>初筛通过</th><th>风格符合</th><th>结构问题</th><th>平均 IoU</th></tr>"""
    ]
    for a, t in totals.items():
        page.append(
            f'<tr><td>{a}</td><td>{t["clear"]}/10</td><td>{t["style"]}/10</td><td>{t["structure"]}</td><td>{t["iou"]}%</td></tr>'
        )
    page.append("</table><p>盲评原始图及回执　")
    for i in range(1, 4):
        page.append(
            f'<a href="blind/sheet-{i}.png">图 {i}</a> · <a href="blind/sheet-{i}.json">回执 {i}</a>　'
        )
    page.append("</p>")
    for code in queue["ids"]:
        src = (
            SOURCE / queue["units"][code]["source"] / "sprites/input" / (code + ".png")
        )
        shutil.copyfile(src, ROOT / (code + ".png"))
        name = read(ROOT / "A" / code / "metrics.json")["name"]
        page.append(f"<section><h2>{code}　{escape(name)}</h2><div>")
        for label, href in [("原图", code + ".png")] + [
            (a, f"{a}/{code}/albedo.png") for a in ARMS
        ]:
            page.append(
                f'<figure><a href="{href}"><img src="{href}" alt="{label}"></a><figcaption>{label}</figcaption></figure>'
            )
        page.append("</div>")
        for a in ARMS:
            r = result[a][code]
            verdict = "初筛通过" if r["passed"] else "待复核"
            style = {"match": "符合", "mismatch": "不符", "uncertain": "不确定"}[r["style"]]
            page.append(
                f'<details><summary>{a} · {verdict} · 风格{style} · 图 {r["sheet"]}</summary>{escape(r["reason"])}</details>'
            )
        page.append("</section>")
    (ROOT / "comparison.html").write_text("".join(page) + "</html>", encoding="utf-8")
    print(totals)
    return totals


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--review",
        action="store_true",
        help="Run three metered blind assessments after generation",
    )
    args = parser.parse_args()
    if args.review:
        blind()
        report()
    else:
        generate()
