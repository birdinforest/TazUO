"""Make representative GIFs and a compact source/HD comparison overview."""

from __future__ import annotations

import argparse
from importlib import import_module
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


viewer = import_module("make-dragon-full-review")
SAMPLES = [
    ("0x003D", 6, 2, 2, "Attack"),
    ("0x003D", 12, 1, 6, "Cast"),
    ("0x003D", 19, 0, 0, "Front flight"),
    ("0x0249", 5, 2, 0, "Mounted fire"),
]
MOTION = {
    "0x003D": {(6, 2): "attack-side", (12, 1): "cast-quarter",
               (19, 0): "flight-front", (21, 2): "aerial-fall-side"},
    "0x0249": {(5, 2): "mounted-fire-side", (8, 2): "mounted-fall-side"},
}


def sequences(page: Path):
    html = page.read_text()
    return json.loads(html.split("const data = ", 1)[1].split(";\nconst $", 1)[0])


def build(data_dir: Path, output: Path):
    palette = viewer.palette_from((data_dir / "hues.mul").read_bytes())
    available = {}
    for graphic, names in MOTION.items():
        root = output / graphic
        for sequence in sequences(root / "review.html"):
            key = sequence["group"], sequence["direction"]
            available[graphic, *key] = sequence
            if key not in names:
                continue
            stem = names[key]
            for suffix, tint in (("", None), ("-hue-2944", palette)):
                viewer.gif(root, sequence, tint, root / "previews" / f"{stem}{suffix}.gif",
                           baseline_label="Previous HD")
    rows = []
    for graphic, group, direction, number, action in SAMPLES:
        entry = next(frame for frame in available[graphic, group, direction]["frames"]
                     if frame["frame"] == number)
        root = output / graphic
        with Image.open(root / entry["images"][0]) as file:
            original = file.convert("RGBA")
        with Image.open(root / entry["images"][2]) as file:
            hd = file.convert("RGBA")
        original = original.resize(hd.size, Image.Resampling.NEAREST)
        rows.append((graphic, group, direction, number, action, original, hd))
    panel_width = max(max(hd.width for *_, hd in rows) + 60, 790)
    row_heights = [max(360, hd.height + 95) for *_, hd in rows]
    sheet = Image.new("RGB", (panel_width * 2, sum(row_heights) + 60), "#26313c")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 21)
    draw.text((20, 18), "Original MUL", font=font, fill="white")
    draw.text((panel_width + 20, 18), "New HD 2x", font=font, fill="white")
    y = 60
    for (graphic, group, direction, number, action, original, hd), height in zip(rows, row_heights):
        draw.rectangle((0, y, panel_width*2, y+height-1), outline="#546474", width=2)
        label = f"{graphic}  {action}  group {group:02d} / direction {direction} / frame {number:02d}"
        draw.text((20, y+12), label, font=font, fill="#dbe7ee")
        for column, sprite in enumerate((original, hd)):
            x = panel_width*column + (panel_width-sprite.width)//2
            top = y+58+(height-70-sprite.height)//2
            sheet.paste(sprite, (x, top), sprite)
        y += height
    sheet.save(output / "comparison-overview.png")
    print(output / "comparison-overview.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.data_dir, args.output)
