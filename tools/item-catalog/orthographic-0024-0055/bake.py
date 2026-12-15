#!/usr/bin/env python3
"""Bake PBR atlases for the rubble, brick, oak and dressed accents."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "art/item/0024-0055-orthographic-v2/textures"
SOURCE = spec_from_file_location("stone_baker", HERE.parent / "orthographic-001a-0023/bake.py")
baker = module_from_spec(SOURCE)
SOURCE.loader.exec_module(baker)
RECIPES = {
    "rubble": ("0024", "stone", {"stone": [132, 128, 111], "wear": 1.16}),
    "brick": ("0033", "stone", {"stone": [135, 122, 112], "wear": .91}),
    "trim": ("0050", "dressing", {"dressing": [153, 137, 122], "wear": 1.03}),
    "oak": ("0037", "oak", {"oak": [126, 87, 61], "wear": .96}),
}


def save(job):
    name, (graphic, role, design), lod, size = job
    folder = OUT / lod
    folder.mkdir(parents=True, exist_ok=True)
    for condition in ("aged", "new"):
        for channel, image in zip(("albedo", "normal", "orm"), baker.maps(graphic, design, role, size, condition == "aged")):
            Image.fromarray(image).save(folder / f"{name}-{condition}-{channel}.png", compress_level=3)


if __name__ == "__main__":
    jobs = [(name, recipe, lod, size) for name, recipe in RECIPES.items() for lod, size in (("high",1024),("low",256))]
    with ProcessPoolExecutor(max_workers=4) as workers:
        for _ in workers.map(save, jobs):
            pass
