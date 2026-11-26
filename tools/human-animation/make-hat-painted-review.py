"""Render original/procedural/painted comparison for every 0x1718 action."""

from __future__ import annotations

import argparse
from collections import defaultdict
import importlib.util
import json
from pathlib import Path

from PIL import Image, ImageDraw


def load_viewer():
    path = Path(__file__).with_name("make-dragon-full-review.py")
    spec = importlib.util.spec_from_file_location("dragon_review", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build(root: Path, previous: Path, hues: Path):
    target = json.loads((root / "0x1718/manifest.json").read_text())
    groups = defaultdict(list)
    for row in target["frames"]:
        relative = f"group-{row['group']:02d}/direction-{row['direction']}"
        number = row["frame"]
        groups[row["group"], row["direction"]].append({
            "frame": number, "center": [row["centerX"], row["centerY"]],
            "size": [row["width"], row["height"]],
            "images": [
                f"../source/0x1718/{relative}/frame-{number:02d}.png",
                f"../../{previous.name}/0x1718/frames-2x/{relative}/0x1718-g{row['group']:02d}-d{row['direction']}-f{number:02d}.png",
                row["2x"]["file"],
            ]})
    sequences = [{"group": group, "direction": direction,
                  "name": f"group-{group:02d}", "frames": sorted(frames, key=lambda x:x["frame"])}
                 for (group, direction), frames in sorted(groups.items())]
    out = root / "0x1718"
    viewer = load_viewer()
    viewer.write_previews(out, sequences, hues,
        title="0x1718 巫师帽 · 画格动画帧评审",
        representatives={(0, 2): "walk-side", (9, 2): "turn-side",
                         (20, 2): "bend-side", (31, 2): "stand-side"},
        baseline_label="Procedural v1", baseline_page_label="程序试验版",
        gif_hue=False, default_direction=2)
    # Compact base-color overview using the same original logical size.
    samples = []
    for group in (0, 9, 20, 31):
        row = next(x for x in target["frames"] if x["group"] == group and
                   x["direction"] == 2 and x["frame"] == 0)
        directory = f"group-{group:02d}/direction-2"
        original = Image.open(root / "source/0x1718" / directory / "frame-00.png").convert("RGBA")
        old = Image.open(previous / "0x1718/frames-4x" / directory /
                         f"0x1718-g{group:02d}-d2-f00.png").convert("RGBA")
        new = Image.open(out / row["4x"]["file"]).convert("RGBA")
        images = [original.resize((row["width"]*8, row["height"]*8), Image.Resampling.NEAREST),
                  old.resize((row["width"]*8, row["height"]*8), Image.Resampling.NEAREST),
                  new.resize((row["width"]*8, row["height"]*8), Image.Resampling.NEAREST)]
        panel = Image.new("RGBA", (600, 230), (37, 47, 58, 255))
        for i, image in enumerate(images):
            panel.alpha_composite(image, (i*200+8, 35))
        draw = ImageDraw.Draw(panel)
        for i, label in enumerate(("Original", "Procedural v1", "Painted v2")):
            draw.text((i*200+8, 8), label, fill="white")
        draw.text((8, 215), f"0x1718 group {group:02d} direction 2 frame 00", fill="white")
        samples.append(panel)
    overview = Image.new("RGBA", (600, 230*len(samples)), (37, 47, 58, 255))
    for i, panel in enumerate(samples):
        overview.alpha_composite(panel, (0, i*230))
    review_dir = root / "review"
    review_dir.mkdir(exist_ok=True)
    overview.convert("RGB").save(review_dir / "original-procedural-painted.png", optimize=True)
    sample = next(x for x in target["frames"] if x["group"] == 0 and
                  x["direction"] == 2 and x["frame"] == 0)
    original = Image.open(root / "source/0x1718/group-00/direction-2/frame-00.png").convert("RGBA")
    painted = Image.open(out / sample["2x"]["file"]).convert("RGBA")
    runtime = Image.new("RGBA", (400, 180), (37, 47, 58, 255))
    for index, image in enumerate((original.resize(painted.size, Image.Resampling.NEAREST), painted)):
        runtime.alpha_composite(image.resize((image.width * 5, image.height * 5),
                                             Image.Resampling.NEAREST), (index * 200 + 8, 35))
    draw = ImageDraw.Draw(runtime)
    draw.text((8, 8), "Original 2x", fill="white")
    draw.text((208, 8), "Painted 2x runtime", fill="white")
    runtime.convert("RGB").save(review_dir / "2x-runtime-sample.png", optimize=True)
    print(f"Wrote review for {len(sequences)} action/direction sequences")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("previous", type=Path)
    parser.add_argument("hues", type=Path)
    args = parser.parse_args()
    build(args.workspace, args.previous, args.hues)
