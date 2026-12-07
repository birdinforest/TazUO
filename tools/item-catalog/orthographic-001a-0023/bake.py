#!/usr/bin/env python3
"""Original per-Graphic albedo, normal and ORM for the stone walls."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "art/item/001a-0023-orthographic-v2/textures"
DESIGNS = json.loads((HERE / "design.json").read_text())["items"]
SOURCE = spec_from_file_location("corner_baker", HERE.parent / "orthographic-0006-000f/bake-0006.py")
timber = module_from_spec(SOURCE)
SOURCE.loader.exec_module(timber)


def maps(graphic, d, role, size, aged):
    bands = 4 if role == "stone" else 1
    out = [[], [], []]
    for band in range(bands):
        width = size // bands
        rng = np.random.default_rng(int(graphic, 16) * 71 + band * 79 + len(role))
        u, v = np.meshgrid((np.arange(width) + .5) / width, (np.arange(size) + .5) / size)
        if role == "oak":
            rgb, height, orm = timber.wood("casing", u, v, aged, 0)
            rgb *= np.array(d["oak"], dtype=float) / [149, 116, 91]
        else:
            wide = timber.noise(u, v, 8, 7, rng)
            coarse = timber.noise(u, v, 23, 17, rng)
            grit = timber.noise(u, v, 88, 71, rng)
            cells = timber.noise(u, v, 44, 32, rng)
            border = np.minimum.reduce((u, 1-u, v, 1-v))
            falloff = np.exp(-border * 24)
            pits = np.maximum(.41-cells, 0) * (1.3*coarse+.26)
            weather = d["wear"] * (1 if aged else .52)
            rim = np.exp(-((border - .083)/.054)**2) * (.29+coarse*.71)
            shade = 1.04 + (wide-.5)*.42 + (coarse-.5)*.33 + (grit-.5)*.40 - pits*weather*.82 - falloff*.29
            offset = [1.0, .84, 1.165, .945][band]
            value = np.array(d[role], dtype=float) * offset * (1 if aged else 1.15)
            chips = np.maximum(coarse*.54 + cells*.46 - .59, 0) * (.45 + grit*.55)
            rgb = value * shade[..., None] + rim[..., None] * [29, 29, 24] * weather
            rgb += chips[..., None] * [62, 61, 50] * weather
            moss = np.maximum(wide * grit - .57, 0) * weather * (.46 if role == "stone" else .19)
            rgb = rgb * (1 - moss[..., None]) + moss[..., None] * [94, 102, 80]
            height = wide*.21 + coarse*.20 + grit*.106 - pits*.33 - falloff*.18
            ao = np.clip(1 - falloff*.39 - pits*.29, .48, 1)
            roughness = np.clip((.87 if aged else .73) + pits*.20 - rim*.13, .55, .98)
            orm = np.stack([ao, roughness, np.zeros_like(u)], axis=-1)
        dy, dx = np.gradient(height.astype(np.float32))
        dx *= width * .046
        dy *= size * .044
        norm = np.sqrt(1 + dx*dx + dy*dy)
        normal = (np.stack([-dx/norm, dy/norm, 1/norm], axis=-1)+1)*127.5
        for pieces, image in zip(out, [rgb, normal, orm*255]):
            pieces.append(image)
    return [np.uint8(np.clip(np.concatenate(tiles, axis=1), 0, 255).round()) for tiles in out]


def save(job):
    graphic, d, role, lod, size = job
    path = OUT / graphic / lod
    path.mkdir(parents=True, exist_ok=True)
    for condition in ("new", "aged"):
        for channel, img in zip(("albedo", "normal", "orm"), maps(graphic, d, role, size, condition == "aged")):
            Image.fromarray(img).save(path / f"{role}-{condition}-{channel}.png", compress_level=3)


if __name__ == "__main__":
    jobs = [(graphic, d, role, lod, size) for graphic, d in DESIGNS.items()
            for role in ("stone", "oak", "dressing") if role in d
            for lod, size in (("high", 1024), ("low", 256))]
    with ProcessPoolExecutor(max_workers=4) as workers:
        for _ in workers.map(save, jobs):
            pass
