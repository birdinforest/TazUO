#!/usr/bin/env python3
"""Author tileable PBR maps without using the source sprite pixels."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "spec.json").read_text())
DESTINATION = HERE.parents[2] / "art/item" / SPEC["assetVersion"] / "textures"


def noise(x, y, seed, waves, frequency):
    rng = np.random.default_rng(seed)
    field = np.zeros_like(x)
    for _ in range(waves):
        a, b = rng.integers(-frequency, frequency + 1, size=2)
        phase = rng.uniform(0, 2 * np.pi)
        field += np.sin(a * x + b * y + phase)
    return field / np.sqrt(waves)


def save(path, channels):
    encoded = np.uint8(np.clip(np.stack(channels, axis=-1), 0, 1) * 255 + .5)
    Image.fromarray(encoded).save(path, optimize=True)


def bake():
    for family, presets in SPEC["materials"].items():
        for condition, params in presets.items():
            for lod, quality in SPEC["lod"].items():
                size = quality["texturePx"]
                u = np.arange(size, dtype=np.float32) * (2 * np.pi / size)
                x, y = np.meshgrid(u, u)
                mineral = family == "stone"
                coarse = noise(x, y, 749 if mineral else 561, 13, 7)
                grain = noise(x, y, 71, 19, 33)
                fine = noise(x, y, 579, 12, 122 if lod == "high" else 47)
                if family == "wood":
                    along = np.sin(x * 41 + 2 * np.sin(y) + .4 * np.sin(3 * y))
                    grain = .68 * along + .32 * grain
                    fine = .62 * np.sin(x * 113 + np.sin(y * 2)) + .38 * fine
                aged = condition == "aged"
                chips = np.maximum(coarse + grain * .32 - (.29 if aged else .88), 0)
                streak = np.sin(x * 53 + 3 * np.sin(y * 4)) if mineral else np.sin(x * 33 + 4 * np.sin(y * 9))
                relief = coarse * .14 + grain * .10 + fine * .042 + streak * .013 - chips * .23
                delta_x = (np.roll(relief, -1, 1) - np.roll(relief, 1, 1)) * params["relief"] * size / 210
                delta_y = (np.roll(relief, 1, 0) - np.roll(relief, -1, 0)) * params["relief"] * size / 210
                mag = np.sqrt(delta_x**2 + delta_y**2 + 1)
                prefix = DESTINATION / lod / f"{family}-{condition}"
                prefix.parent.mkdir(parents=True, exist_ok=True)
                save(prefix.with_name(prefix.name + "-normal.png"),
                     [(-delta_x / mag + 1) / 2, (-delta_y / mag + 1) / 2, (1 / mag + 1) / 2])
                value = 1 + coarse * .073 + grain * .035 + fine * .022 - chips * (.25 if aged else .095)
                colors = [channel / 255 * value for channel in params["rgb"]]
                if aged and not mineral:
                    verdigris = np.clip((coarse + grain * .4 - .34) * .24, 0, .27)
                    colors = [v * (1 - verdigris) + c * verdigris
                              for v, c in zip(colors, [.23, .56, .45])]
                save(prefix.with_name(prefix.name + "-albedo.png"), colors)
                occlusion = np.clip(1 - chips * .21 - np.maximum(-relief, 0) * .16, .65, 1)
                roughness = np.clip(params["roughness"] + grain * .064 + chips * .19, .18, .98)
                metalness = np.clip(params["metalness"] * (1 - chips * .45), 0, 1)
                save(prefix.with_name(prefix.name + "-orm.png"), [occlusion, roughness, metalness])


if __name__ == "__main__":
    bake()
