"""Test direct alpha-aware 4x-to-2x resizing on 0x1718 side walk only."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


GRAPHIC = "0x1718"
METHODS = {"lanczos": Image.Resampling.LANCZOS,
           "bicubic": Image.Resampling.BICUBIC}
BACKGROUNDS = {"dark": (37, 47, 58), "light": (235, 235, 235)}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def aligned(sprite: Image.Image, row: dict, background: tuple[int, int, int]) -> Image.Image:
    canvas = Image.new("RGBA", (80, 64), background + (255,))
    canvas.alpha_composite(sprite, (40 - row["centerX"] * 2, 112 - row["centerY"] * 2))
    return canvas.convert("RGB")


def temporal_highpass(frames: list[Image.Image], bounds: tuple[int, int, int, int]) -> float:
    gray = [cv2.cvtColor(np.asarray(frame.crop(bounds)), cv2.COLOR_RGB2GRAY).astype(np.float32)
            for frame in frames]
    return float(np.mean([np.abs(cv2.Laplacian(gray[index], cv2.CV_32F) -
                                 cv2.Laplacian(gray[index - 1], cv2.CV_32F)).mean()
                          for index in range(1, len(gray))]))


def build(root: Path) -> None:
    target = root / GRAPHIC
    rows = sorted((row for row in json.loads((target / "manifest.json").read_text())["frames"]
                   if row["group"] == 0 and row["direction"] == 2),
                  key=lambda row: row["frame"])
    if len(rows) != 10 or [row["frame"] for row in rows] != list(range(10)):
        raise ValueError("Side-walk sequence is not the expected ten frames")
    result = root / "review/side-resize-test"
    result.mkdir(parents=True, exist_ok=True)
    images: dict[str, list[Image.Image]] = {name: [] for name in ("current", *METHODS)}
    records = []
    mask_union = Image.new("L", (80, 64))
    for row in rows:
        four_path = target / row["4x"]["file"]
        four = Image.open(four_path).convert("RGBA")
        current = Image.open(target / row["2x"]["file"]).convert("RGBA")
        if four.size != tuple(row["4x"]["size"]) or current.size != tuple(row["2x"]["size"]):
            raise ValueError(f"Frame geometry drift: {row['frame']}")
        frame_record = {"group": 0, "direction": 2, "frame": row["frame"],
                        "centerX": row["centerX"], "centerY": row["centerY"],
                        "source4x": row["4x"]["file"], "source4xSha256": sha(four_path)}
        variants = {"current": current}
        for name, method in METHODS.items():
            # Pillow converts RGBA to premultiplied RGBa internally when
            # applying BICUBIC or LANCZOS. No palette, donor pixels, blur, or
            # per-channel alpha reconstruction is added to the 4x master.
            smaller = four.resize(current.size, method)
            pixels = np.asarray(smaller)
            if np.any(pixels[pixels[..., 3] == 0, :3]):
                raise ValueError(f"Transparent RGB was not cleared: {name}, {row['frame']}")
            path = result / name / f"0x1718-g00-d2-f{row['frame']:02d}.png"
            path.parent.mkdir(exist_ok=True)
            smaller.save(path, optimize=True)
            variants[name] = smaller
            frame_record[name] = {"file": path.relative_to(root).as_posix(),
                                  "sha256": sha(path)}
        for name, image in variants.items():
            images[name].append(image)
            mask = Image.new("L", mask_union.size)
            mask.paste(image.getchannel("A"),
                       (40 - row["centerX"] * 2, 112 - row["centerY"] * 2))
            mask_union = Image.fromarray(np.maximum(np.asarray(mask_union), np.asarray(mask)))
        records.append(frame_record)

    bounds = mask_union.getbbox()
    if bounds is None:
        raise ValueError("Empty walk sequence")
    bounds = (max(0, bounds[0] - 4), max(0, bounds[1] - 4),
              min(80, bounds[2] + 4), min(64, bounds[3] + 4))
    names = ("current", "lanczos", "bicubic")
    dark = {name: [aligned(image, row, BACKGROUNDS["dark"])
                   for image, row in zip(images[name], rows)] for name in names}
    metrics = {}
    for name in names:
        partial_alpha = sum(int(np.count_nonzero((np.asarray(image.getchannel("A")) > 0) &
                                                   (np.asarray(image.getchannel("A")) < 255)))
                            for image in images[name])
        edge_detail = []
        for image in images[name]:
            pixels = np.asarray(image)
            gray = cv2.cvtColor(pixels[..., :3], cv2.COLOR_RGB2GRAY).astype(np.float32)
            inside = cv2.erode((pixels[..., 3] > 250).astype(np.uint8),
                               np.ones((3, 3), np.uint8)).astype(bool)
            edge_detail.append(float(np.abs(cv2.Laplacian(gray, cv2.CV_32F))[inside].mean()))
        metrics[name] = {"partlyTransparentPixels": partial_alpha,
                         "meanInteriorLaplacian": float(np.mean(edge_detail)),
                         "meanAdjacentFrameHighpass": temporal_highpass(dark[name], bounds)}

    scale = 6
    cell = ((bounds[2] - bounds[0]) * scale, (bounds[3] - bounds[1]) * scale)
    def panel(index: int, background: str) -> Image.Image:
        image = Image.new("RGB", (cell[0] * 3, cell[1] + 24), BACKGROUNDS[background])
        draw = ImageDraw.Draw(image)
        for col, name in enumerate(names):
            sprite = aligned(images[name][index], rows[index], BACKGROUNDS[background])
            sprite = sprite.crop(bounds).resize(cell, Image.Resampling.NEAREST)
            image.paste(sprite, (col * cell[0], 24))
            draw.text((col * cell[0] + 4, 4), f"{name}  frame {index:02d}",
                      fill="white" if background == "dark" else (0, 0, 0))
        return image

    still = Image.new("RGB", (cell[0] * 3, (cell[1] + 24) * 2))
    for index, background in enumerate(("dark", "light")):
        still.paste(panel(0, background), (0, index * (cell[1] + 24)))
    still.save(result / "frame-00-edge-comparison.png", optimize=True)
    motion = [panel(index, "dark") for index in range(10)]
    motion[0].save(result / "walk-side-comparison.apng", format="PNG", save_all=True,
                   append_images=motion[1:], duration=100, loop=0, disposal=0, blend=0)
    motion[0].save(result / "walk-side-comparison.gif", save_all=True,
                   append_images=motion[1:], duration=100, loop=0)
    report = {"graphic": GRAPHIC, "sequence": "group-00/direction-2",
              "scope": "offline test only; runtime pack and production manifest unchanged",
              "source": "existing painted 4x frames", "methods": list(names),
              "metrics": metrics, "frames": records}
    (result / "test-manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    build(parser.parse_args().workspace)
