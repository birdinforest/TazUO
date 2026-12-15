#!/usr/bin/env python3
"""Bake new, aged surface maps for the timber boards, posts and cut ends."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "art/item/0010-0019-orthographic-v2/textures"
DESIGNS = json.loads((HERE / "design.json").read_text())["items"]
SOURCE = spec_from_file_location("timber_baker", HERE.parent / "orthographic-0006-000f/bake-0007-000f.py")
timber = module_from_spec(SOURCE)
SOURCE.loader.exec_module(timber)


def cut_end(size, aged, graphic, design):
    u, v = np.meshgrid((np.arange(size) + .5) / size, (np.arange(size) + .5) / size)
    rng = np.random.default_rng(int(graphic, 16) * 131)
    mottling = timber.base.noise(u, v, 14, 17, rng)
    pores = timber.base.noise(u, v, 61, 58, rng)
    radial = np.hypot((u - .26) * 1.4, v - .67)
    growth = np.sin(radial * 101 + mottling * 1.45)
    checks = np.maximum(0, .37 - timber.base.noise(u, v, 24, 6, rng))
    value = 1 + growth * .051 + (mottling - .5) * .16 + (pores - .5) * .07 - checks * (.41 if aged else .15)
    base = np.array(design["endgrain"], dtype=float) * (1 if aged else 1.11)
    rgb = base * value[..., None]
    relief = growth * .06 + pores * .038 - checks * .24
    dy, dx = np.gradient(relief)
    dx *= size * .045
    dy *= size * .045
    norm = np.sqrt(1 + dx * dx + dy * dy)
    normal = (np.stack([-dx / norm, dy / norm, 1 / norm], axis=-1) + 1) * 127.5
    orm = np.stack([1 - checks * .41, np.clip((.86 if aged else .71) + (mottling - .5) * .10, 0, 1),
                    np.zeros_like(u)], axis=-1) * 255
    return [np.uint8(np.clip(bitmap, 0, 255).round()) for bitmap in (rgb, normal, orm)]


def save(job):
    graphic, role, lod, size = job
    design = DESIGNS[graphic]
    folder = OUT / graphic / lod
    folder.mkdir(parents=True, exist_ok=True)
    for condition in ("new", "aged"):
        aged = condition == "aged"
        images = cut_end(size, aged, graphic, design) if role == "endgrain" else timber.maps(role, size, aged, graphic, design)
        for channel, image in zip(("albedo", "normal", "orm"), images):
            Image.fromarray(image).save(folder / f"{role}-{condition}-{channel}.png", compress_level=3)


if __name__ == "__main__":
    jobs = [(graphic, role, lod, size) for graphic, design in DESIGNS.items()
            for role in ("boards", "casing", "endgrain") if role in design
            for lod, size in (("high", 1024), ("low", 256))]
    with ProcessPoolExecutor(max_workers=4) as workers:
        for _ in workers.map(save, jobs):
            pass
