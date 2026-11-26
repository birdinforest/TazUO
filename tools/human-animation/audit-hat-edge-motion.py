"""Compare the archived and current 0x1718 edge and side-walk motion."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


BG = (37, 47, 58)


def frame_path(base: Path, density: int, row: dict) -> Path:
    return base / f"frames-{density}x" / f"group-{row['group']:02d}" / f"direction-{row['direction']}" / (
        f"0x1718-g{row['group']:02d}-d{row['direction']}-f{row['frame']:02d}.png")


def edge_dark_fraction(base: Path, rows: list[dict]) -> float:
    dark = edge = 0
    for row in rows:
        pixels = np.asarray(Image.open(frame_path(base, 4, row)).convert("RGBA"))
        mask = pixels[..., 3] > 127
        band = mask & (cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3) <= 4)
        gray = cv2.cvtColor(pixels[..., :3], cv2.COLOR_RGB2GRAY)
        dark += int(np.count_nonzero(band & (gray < 45)))
        edge += int(np.count_nonzero(band))
    return dark / edge


def side_frames(base: Path, rows: list[dict]) -> tuple[list[Image.Image], list[np.ndarray]]:
    frames, masks = [], []
    for row in rows:
        image = Image.open(frame_path(base, 2, row)).convert("RGBA")
        canvas = Image.new("RGBA", (80, 48), BG + (255,))
        alpha = Image.new("L", (80, 48))
        xy = (40 - row["centerX"] * 2, 96 - row["centerY"] * 2)
        canvas.alpha_composite(image, xy)
        alpha.paste(image.getchannel("A"), xy)
        frames.append(canvas.convert("RGB"))
        masks.append(np.asarray(alpha) > 127)
    return frames, masks


def temporal_highpass(frames: list[Image.Image], masks: list[np.ndarray]) -> float:
    roi = np.logical_or.reduce(masks)
    ys, xs = np.where(roi)
    x0, x1 = max(0, xs.min()-3), min(roi.shape[1], xs.max()+4)
    y0, y1 = max(0, ys.min()-3), min(roi.shape[0], ys.max()+4)
    gray = [cv2.cvtColor(np.asarray(frame), cv2.COLOR_RGB2GRAY)[y0:y1, x0:x1].astype(np.float32)
            for frame in frames]
    return float(np.mean([np.abs(cv2.Laplacian(gray[i], cv2.CV_32F) -
                                 cv2.Laplacian(gray[i-1], cv2.CV_32F)).mean()
                          for i in range(1, len(gray))]))


def audit(root: Path):
    rows = json.loads((root / "0x1718/manifest.json").read_text())["frames"]
    archive = root / "versions/v2.0.0-strong-source-shading"
    current = root / "0x1718"
    walk = sorted((row for row in rows if row["group"] == 0 and row["direction"] == 2),
                  key=lambda row: row["frame"])
    old_frames, old_masks = side_frames(archive, walk)
    new_frames, new_masks = side_frames(current, walk)
    result = {
        "graphic": "0x1718", "sequence": "group-00/direction-2", "frameCount": len(rows),
        "method": "4x edge band within four pixels: grayscale below 45; 2x anchored walk: mean adjacent-frame Laplacian difference within union silhouette bounding box plus three pixels",
        "before": {"edgeDarkFraction": edge_dark_fraction(archive, rows),
                   "walkTemporalHighpass": temporal_highpass(old_frames, old_masks)},
        "after": {"edgeDarkFraction": edge_dark_fraction(current, rows),
                  "walkTemporalHighpass": temporal_highpass(new_frames, new_masks)},
    }
    if result["after"]["edgeDarkFraction"] >= .05 or \
            result["after"]["walkTemporalHighpass"] >= .8 * result["before"]["walkTemporalHighpass"]:
        raise ValueError(f"Edge or walk-motion regression: {result}")
    review = root / "review"
    review.mkdir(exist_ok=True)
    (review / "edge-motion-audit.json").write_text(json.dumps(result, indent=2) + "\n")

    still = Image.new("RGB", (640, 258), BG)
    draw = ImageDraw.Draw(still)
    for col, label, source in ((0, "Painted v2.0.0", old_frames[0]),
                               (1, "Repaired v2.0.1", new_frames[0])):
        enlarged = source.resize((320, 192), Image.Resampling.NEAREST)
        still.paste(enlarged, (col * 320, 34))
        draw.text((col * 320 + 8, 8), label, fill="white")
    still.save(review / "edge-before-after.png", optimize=True)
    animation = []
    for index, (old, new) in enumerate(zip(old_frames, new_frames)):
        panel = Image.new("RGB", (640, 222), BG)
        panel.paste(old.resize((320, 192), Image.Resampling.NEAREST), (0, 30))
        panel.paste(new.resize((320, 192), Image.Resampling.NEAREST), (320, 30))
        ImageDraw.Draw(panel).text((8, 7), f"Before / After    frame {index:02d}", fill="white")
        animation.append(panel)
    animation[0].save(review / "walk-before-after.gif", save_all=True,
                      append_images=animation[1:], duration=100, loop=0, optimize=False)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    audit(parser.parse_args().workspace)
