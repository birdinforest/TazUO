#!/usr/bin/env python3
"""Bake per-Graphic wood, window trim and iron PBR sets."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "art/item/0007-000f-material-v3/textures"
PROFILES = json.loads((HERE / "material-profiles.json").read_text())
SOURCE = spec_from_file_location("corner_baker", HERE / "bake-0006.py")
base = module_from_spec(SOURCE)
SOURCE.loader.exec_module(base)


def maps(role, size, aged, graphic, profile):
    bands = 6 if role == "boards" else 1
    pixels = [[], [], []]
    for band in range(bands):
        width = (band + 1) * size // bands - band * size // bands
        u, v = np.meshgrid((np.arange(width) + .5) / width, (np.arange(size) + .5) / size)
        rng = np.random.default_rng(int(graphic, 16) * 71 + band * 117 + len(role))
        patch = base.noise(u, v, 7, 19, rng)
        edge = np.minimum(u, 1 - u)
        if role == "iron":
            rgb, relief, orm = base.iron(u, v, aged)
            rgb *= profile["steel"]
        else:
            shared = "casing" if role == "window" else role
            rgb, relief, orm = base.wood(shared, u, v, aged, band)
            tint = np.array(profile[role], dtype=float)
            neutral = {"boards": [124, 95, 72], "rails": [139, 110, 83], "casing": [149, 116, 91]}[shared]
            rgb *= tint / neutral

            if role == "boards":
                split = np.exp(-np.maximum(0, edge - .02) * 31)
                rgb *= (1 - split * .21 * profile["seams"])[..., None]
                orm[..., 0] *= 1 - split * .15 * profile["seams"]
                relief -= split * .10
            else:
                breadth = 17 if role == "window" else 14
                worn = np.exp(-edge * breadth) * (.38 + patch * .62) * profile["wear"]
                gain = [27, 23, 12] if role == "window" else [25, 24, 22]
                rgb += worn[..., None] * np.array(gain) * (1 if aged else .48)
                orm[..., 1] -= worn * .09
            rgb += (patch - .5)[..., None] * np.array([16, 15, 13]) * (1 if aged else .46)
        dy, dx = np.gradient(relief.astype(np.float32))
        dx *= width * (.052 if role == "iron" else .031)
        dy *= size * (.052 if role == "iron" else .010)
        mag = np.sqrt(1 + dx * dx + dy * dy)
        normal = (np.stack([-dx / mag, dy / mag, 1 / mag], axis=-1) + 1) * 127.5
        for slices, bitmap in zip(pixels, [rgb, normal, orm * 255]):
            slices.append(bitmap)
    return [np.uint8(np.clip(np.concatenate(slices, axis=1), 0, 255).round()) for slices in pixels]


def save(job):
    graphic, role, lod, size = job
    profile = PROFILES[graphic]
    folder = OUT / graphic / lod
    folder.mkdir(parents=True, exist_ok=True)
    for condition in ("new", "aged"):
        for channel, bitmap in zip(("albedo", "normal", "orm"), maps(role, size, condition == "aged", graphic, profile)):
            Image.fromarray(bitmap).save(folder / f"{role}-{condition}-{channel}.png", compress_level=3)


if __name__ == "__main__":
    jobs = [(graphic, role, lod, size) for graphic, profile in PROFILES.items()
            for role in ("boards", "rails", "casing", "window", "iron")
            if role in profile or (role == "iron" and "steel" in profile)
            for lod, size in (("high", 1024), ("low", 256))]
    with ProcessPoolExecutor(max_workers=4) as workers:
        for _ in workers.map(save, jobs):
            pass
