"""Place three separately painted rows into a 0x13FF guide grid."""

from __future__ import annotations

import hashlib
import json
import math
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x13FF-native-4x-v2"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def alpha_lanczos(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    return image.convert("RGBa").resize(size, Image.Resampling.LANCZOS).convert("RGBA")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("board", type=int, choices=[62, 80])
    args = parser.parse_args()
    board_id = f"0x13FF-board-{args.board:03d}"
    plan = json.loads((WORK / "board-plan.json").read_text())["boards"][args.board]
    source_paths = [WORK / f"boards/painted/{board_id}-row0.png",
                    WORK / f"boards/painted/{board_id}-row1.png",
                    WORK / f"boards/painted/{board_id}-row2-repaired.png"]
    source_images = [Image.open(path).convert("RGBA") for path in source_paths]
    if any(image.width % 3 != 0 or image.width < 1000 for image in source_images):
        raise ValueError("Unexpected row layout")
    canvas = Image.new("RGBA", (1254, 1254), (0, 0, 0, 0))
    density = 10 * canvas.width / 1024
    records = []
    for cell in plan["cells"]:
        index = cell["cellIndex"]
        row, col = divmod(index, 3)
        source_width = source_images[row].width // 3
        slot = np.array(source_images[row].crop((col * source_width, 0,
                                                  (col + 1) * source_width,
                                                  source_images[row].height)))
        alpha = slot[:, :, 3]
        count, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 8).astype(np.uint8), 8)
        if count < 2:
            raise ValueError(f"Empty row {row} cell {col}")
        areas = [int(stats[i, cv2.CC_STAT_AREA]) for i in range(1, count)]
        largest = max(areas)
        kept = [i for i in range(1, count)
                if stats[i, cv2.CC_STAT_AREA] >= max(80, largest * 0.01)]
        mask = cv2.dilate(np.isin(labels, kept).astype(np.uint8),
                          np.ones((5, 5), np.uint8)) > 0
        slot[:, :, 3][~mask] = 0
        slot[:, :, :3][slot[:, :, 3] == 0] = 0
        yy, xx = np.where(slot[:, :, 3] > 0)
        left, top = int(xx.min()), int(yy.min())
        right, bottom = int(xx.max()) + 1, int(yy.max()) + 1
        painted = Image.fromarray(slot[top:bottom, left:right], "RGBA")
        target_w = cell["width"] * density * 1.10
        target_h = cell["height"] * density * 1.10
        factor = min(target_w / painted.width, target_h / painted.height)
        resized = alpha_lanczos(painted, (max(1, math.floor(painted.width * factor + 0.5)),
                                           max(1, math.floor(painted.height * factor + 0.5))))
        guide_left, guide_top, guide_w, guide_h = cell["guideCrop"]
        center_x = (guide_left + guide_w / 2) * canvas.width / 1024
        center_y = (guide_top + guide_h / 2) * canvas.height / 1024
        x = math.floor(center_x - resized.width / 2 + 0.5)
        y = math.floor(center_y - resized.height / 2 + 0.5)
        cell_x0 = round(col * canvas.width / 3)
        cell_x1 = round((col + 1) * canvas.width / 3)
        cell_y0 = round(row * canvas.height / 3)
        cell_y1 = round((row + 1) * canvas.height / 3)
        if x < cell_x0 + 5 or y < cell_y0 + 5 or x + resized.width > cell_x1 - 5 or y + resized.height > cell_y1 - 5:
            raise ValueError(f"Painted cell {index} exceeds its slot")
        canvas.alpha_composite(resized, (x, y))
        records.append({"cellIndex": index, "rowSource": str(source_paths[row].relative_to(WORK)),
                        "sourceCrop": [col * source_width + left, top, right - left, bottom - top],
                        "nativeScale": factor, "placedCrop": [x, y, resized.width, resized.height]})
    output = WORK / plan["painted"]
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output, optimize=True)
    (WORK / f"boards/painted/{board_id}-composite.json").write_text(
        json.dumps({"board": str(output.relative_to(WORK)), "boardSha256": digest(output),
                    "rowSources": [{"file": str(path.relative_to(WORK)), "sha256": digest(path)}
                                   for path in source_paths], "cells": records}, indent=2) + "\n")
    print(f"Composited {len(records)} native painted cells into {output}")


if __name__ == "__main__":
    main()
