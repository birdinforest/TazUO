"""Reprocess selected single-item masters in ComfyUI without new diffusion."""
import argparse
import html
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from art_storage import ensure_art_dir
import uo_comfy_ids as batch
import uo_pc15 as pc
from uo_comfy_ids import OUT, read, write


def replay(root):
    if root.parent.resolve() != OUT.resolve() or not (root / "queue.json").is_file():
        raise ValueError("Expected a completed production queue on T5")
    target = ensure_art_dir(OUT / (root.name + "-clean-v4"))
    dest = target / "sprites"
    for sub in ("input", "jobs", "4x", "overlays", "previous"):
        (dest / sub).mkdir(exist_ok=True, parents=True)
    engine, _, evaluator = batch.engine()
    meta, checks, cards = {}, {}, []
    for code, _, selected, flag, check in pc.files_for(root):
        src = selected / "sprites"
        old = src / "jobs" / code
        if not old.is_dir():
            raise ValueError("Use intact group workflow for " + code)
        item, paths, _, _, warnings = pc.candidate(selected, code, check)
        prev = dest / "previous" / (code + ".png")
        original = dest / "input" / prev.name
        shutil.copyfile(paths["original.png"], original)
        shutil.copyfile(paths[code + "-albedo.png"], prev)
        meta[code] = read(src / "input/metadata.json")[code]
        audit = read(old / "detail.json")
        n = audit["selected"]
        cfg = audit["attempts"][n-1]["settings"]
        job = dest / "jobs" / code
        stage = job / "attempt-1"
        source = Image.open(original).convert("RGBA")
        patch = source.crop(cfg["box"])
        result = batch.generate(engine, patch, item["name"], stage, item["material"],
                                False, cfg, paint_from=old / f"attempt-{n}")
        if read(stage / "workflow.json")["17"]["class_type"] != "LoadImage":
            raise ValueError("Expected a frozen master")
        batch.detail.check_edge(patch, result)
        for f in ["workflow.json", "receipt.json", "master.png"]:
            shutil.copyfile(stage / f, job / f)
        full = batch.restore_patch(job, stage, source, patch, cfg["box"])
        path = dest / "4x" / prev.name
        full.save(path)
        prior = Image.open(prev)
        alpha_error = np.abs(np.asarray(prior, dtype=int)[:, :, 3] - np.asarray(full)[:, :, 3])
        if alpha_error.max() > 3:
            raise ValueError("Alpha changed " + code)
        raw = Image.open(job / "master.png")
        stats = [batch.detail.inspect(source, raw, im, item["name"])["final"]["fineContrast"]
                 for im in (prior, full)]
        excess = [int((batch.detail.edge_error(source, im) > 1.1).sum()) for im in (prior, full)]
        row = batch.evaluate(evaluator, original, path, dest / "overlays" / prev.name)
        row.update(material=item["material"], sha256=pc.digest(path.read_bytes()),
                   channels=batch.maps_for(job, dest / "4x", code, None),
                   warnings=["同母图材质复测，原版意见供参考", *warnings], fineContrast=stats,
                   edgeDeviations=excess, maxAlphaError=int(alpha_error.max()))
        if flag:
            row["warnings"].append(flag["reason"])
        checks[code] = row
        write(job / "detail.json", dict(selected=1, attempts=[dict(settings=dict(cfg, profile="clean-v4"))],
                                         previousAttempt=n, source=str(old.relative_to(OUT))))
        cards.append(f'<h2>{code} {html.escape(item["name"])}</h2><section style="--orig:{full.width}px">' +
                     ''.join(f'<figure><img src="{folder}/{code}.png"><figcaption>{title}</figcaption></figure>'
                             for folder, title in [("input", "原图 ×4"), ("previous", "上版"), ("4x", "新版")]) +
                     f'</section><p>外缘通道高于原色 {excess[0]} → {excess[1]} 像素 · 内部局部对比 {stats[0]:.2f} → {stats[1]:.2f}</p>')
        print(code, excess, stats, flush=True)
    write(dest / "input/metadata.json", meta)
    write(dest / "report.json", dict(checks=checks, groups={}))
    write(target / "status.json", dict(ids=list(meta)))
    (target / "production").mkdir(exist_ok=True)
    write(target / "production/result.json", dict(repairIds=[], astraOutstanding={}, materialOnly=True))
    (dest / "review.html").write_text("""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>同母图 · 边缘与清晰度</title><style>body{font:16px system-ui;color:#eee;background:#171c21;margin:4vw}
section{display:flex;gap:10px;overflow:auto}figure{margin:0;text-align:center}figure:first-child img{image-rendering:pixelated}
figure:first-child{flex:none;width:var(--orig,176px)}figure:first-child img{width:100%}img{background:#353c46;max-width:none}
#light:checked~section img{background:white}#black:checked~section img{background:black}</style>
<h1>同母图 · 边缘与清晰度</h1><p>复用存档母图，沿用原有 Alpha 计算。外缘按周围覆盖率低于 59.5% 取样，允许 1 个色阶的量化误差。高于原色的像素数并非白边缺陷数。原稿审核意见仅供参考。</p>
<input id="dark" type="radio" name="bg" checked><label for="dark">灰底</label>
<input id="light" type="radio" name="bg"><label for="light">白底</label>
<input id="black" type="radio" name="bg"><label for="black">黑底</label>""" + "".join(cards))
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queue", type=Path)
    args = parser.parse_args()
    print(replay(args.queue.absolute()))
