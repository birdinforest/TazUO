"""Create equal-size original/HD comparisons with source animation anchors."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw


GRAPHICS = ("0x201D", "0x1718", "0x13FF")
GROUPS = (0, 9, 15, 20, 31)
BACKGROUND = (37, 46, 59, 255)


def pair(root: Path, graphic: str, group: int, direction: int,
         frame_number: int, bounds: tuple[int, int, int, int], scale: int) -> Image.Image:
    original = root / "source" / graphic / f"group-{group:02d}" / f"direction-{direction}" / f"frame-{frame_number:02d}.png"
    finished = root / graphic / "frames-4x" / f"group-{group:02d}" / f"direction-{direction}" / f"{graphic}-g{group:02d}-d{direction}-f{frame_number:02d}.png"
    with Image.open(original) as image:
        source = image.convert("RGBA")
    with Image.open(finished) as image:
        hd = image.convert("RGBA")
    if scale != 4:
        hd = hd.resize((source.width * scale, source.height * scale), Image.Resampling.NEAREST)
    source = source.resize((source.width * scale, source.height * scale), Image.Resampling.NEAREST)
    left, top, right, bottom = bounds
    panel_width = (right - left) * scale + 28
    panel_height = (bottom - top) * scale + 38
    panel = Image.new("RGBA", (panel_width * 2, panel_height), BACKGROUND)
    manifest = json.loads((root / graphic / "manifest.json").read_text())
    row = next(r for r in manifest["frames"] if (r["group"], r["direction"], r["frame"]) ==
               (group, direction, frame_number))
    frame_left = -row["centerX"]
    frame_top = -row["height"] - row["centerY"]
    px = 14 + (frame_left - left) * scale
    py = 28 + (frame_top - top) * scale
    panel.alpha_composite(source, (px, py))
    panel.alpha_composite(hd, (panel_width + px, py))
    draw = ImageDraw.Draw(panel)
    draw.text((12, 8), f"{graphic} g{group:02d} d{direction} f{frame_number:02d} ORIGINAL", fill="white")
    draw.text((panel_width + 12, 8), "4x HD", fill="white")
    return panel


def build(root: Path) -> None:
    review = root / "review"
    review.mkdir(parents=True, exist_ok=True)
    contact = []
    first_samples = []
    for graphic in GRAPHICS:
        manifest = json.loads((root / graphic / "manifest.json").read_text())
        by_slot = {}
        for row in manifest["frames"]:
            by_slot.setdefault((row["group"], row["direction"]), []).append(row)
        scale = 4 if graphic == "0x201D" else 8
        samples = []
        for group in GROUPS:
            rows = by_slot[(group, 2)]
            bounds = (min(-r["centerX"] for r in rows),
                      min(-r["height"]-r["centerY"] for r in rows),
                      max(r["width"]-r["centerX"] for r in rows),
                      max(-r["centerY"] for r in rows))
            sample = pair(root, graphic, group, 2, 0, bounds, scale)
            samples.append(sample)
            if group == 0:
                animation = [pair(root, graphic, group, 2, r["frame"], bounds, scale)
                             for r in rows]
                animation[0].save(review / f"{graphic}-g00-d2-original-vs-hd.gif",
                                  save_all=True, append_images=animation[1:], duration=100,
                                  loop=0, optimize=False, disposal=2)
        width = max(im.width for im in samples)
        height = max(im.height for im in samples)
        strip = Image.new("RGBA", (width, height * len(samples)), BACKGROUND)
        for index, im in enumerate(samples):
            strip.alpha_composite(im, (0, height * index))
        strip.convert("RGB").save(review / f"{graphic}-five-actions.png", optimize=True)
        contact.append(strip)
        first_samples.append(samples[0])
    width = max(im.width for im in contact)
    height = sum(im.height for im in contact)
    overview = Image.new("RGBA", (width, height), BACKGROUND)
    offset = 0
    for strip in contact:
        overview.alpha_composite(strip, (0, offset))
        offset += strip.height
    overview.convert("RGB").save(review / "all-equipment-original-vs-hd.png", optimize=True)
    compact = Image.new("RGBA", (max(im.width for im in first_samples),
                                  sum(im.height for im in first_samples) + 20 * (len(first_samples) - 1)),
                        BACKGROUND)
    offset = 0
    for sample in first_samples:
        compact.alpha_composite(sample, (0, offset))
        offset += sample.height + 20
    compact.convert("RGB").save(review / "three-item-original-vs-hd.png", optimize=True)
    print("Wrote original/HD contact sheets and three walk GIFs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    build(parser.parse_args().workspace)
