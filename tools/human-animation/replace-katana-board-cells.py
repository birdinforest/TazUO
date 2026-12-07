"""Insert newly painted fragmented poses into one existing native RGBA board."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x13FF-native-4x-v2"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("board", type=int)
    parser.add_argument("row", type=int)
    parser.add_argument("cells", nargs="+", type=int)
    parser.add_argument("--strip", type=Path, required=True)
    parser.add_argument("--single", action="store_true", help="Input contains one sprite pair, not a three-column strip")
    args = parser.parse_args()
    board_plan = json.loads((WORK / "board-plan.json").read_text())["boards"][args.board]
    board_id = board_plan["boardId"]
    original = WORK / board_plan["painted"]
    backup = WORK / f"boards/drafts/{board_id}-before-multipart.png"
    base = Image.open(original).convert("RGBA")
    strip_path = args.strip.resolve()
    strip = Image.open(strip_path).convert("RGBA")
    if base.size != (1254, 1254) or (not args.single and strip.width % 3):
        raise ValueError("Unexpected board or strip size")
    output = base.copy()
    records = []
    for index in args.cells:
        if index // 3 != args.row:
            raise ValueError(f"Cell {index} is not in row {args.row}")
        cell = board_plan["cells"][index]
        col = index % 3
        source_slot_width = strip.width if args.single else strip.width // 3
        source_x0 = 0 if args.single else col * source_slot_width
        source_pixels = np.array(strip.crop((source_x0, 0,
                                             source_x0 + source_slot_width, strip.height)))
        alpha = source_pixels[:, :, 3]
        count, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 8).astype(np.uint8), 8)
        areas = sorted([int(stats[i, cv2.CC_STAT_AREA]) for i in range(1, count)], reverse=True)
        if len(areas) < 2 or areas[1] < 100:
            raise ValueError(f"Replacement cell {index} has no two painted fragments: {areas[:4]}")
        keep_ids = [i for i in range(1, count)
                    if stats[i, cv2.CC_STAT_AREA] >= max(50, areas[0] * 0.005)]
        keep = cv2.dilate(np.isin(labels, keep_ids).astype(np.uint8),
                          np.ones((5, 5), np.uint8)) > 0
        source_pixels[:, :, 3][~keep] = 0
        source_pixels[:, :, :3][source_pixels[:, :, 3] == 0] = 0
        yy, xx = np.where(source_pixels[:, :, 3] > 0)
        left, top = int(xx.min()), int(yy.min())
        right, bottom = int(xx.max()) + 1, int(yy.max()) + 1
        painted = Image.fromarray(source_pixels[top:bottom, left:right], "RGBA")
        density = 1254 / 1024 * 10
        scale = min(cell["width"] * density * 1.1 / painted.width,
                    cell["height"] * density * 1.1 / painted.height)
        resized = painted.convert("RGBa").resize(
            (max(1, math.floor(painted.width * scale + .5)),
             max(1, math.floor(painted.height * scale + .5))),
            Image.Resampling.LANCZOS).convert("RGBA")
        guide_left, guide_top, guide_w, guide_h = cell["guideCrop"]
        center_x = (guide_left + guide_w / 2) * 1254 / 1024
        center_y = (guide_top + guide_h / 2) * 1254 / 1024
        x = math.floor(center_x - resized.width / 2 + .5)
        y = math.floor(center_y - resized.height / 2 + .5)
        target_box = (col * 418, args.row * 418, (col + 1) * 418, (args.row + 1) * 418)
        if x < target_box[0] + 5 or y < target_box[1] + 5 or x + resized.width > target_box[2] - 5 or y + resized.height > target_box[3] - 5:
            raise ValueError(f"Replacement cell {index} exceeds its slot")
        output.paste((0, 0, 0, 0), target_box)
        output.alpha_composite(resized, (x, y))
        records.append({"cellIndex": index, "sourceComponentAreas": areas,
                        "sourceCrop": [source_x0 + left, top,
                                       painted.width, painted.height],
                        "nativeScale": scale, "placedCrop": [x, y, resized.width, resized.height]})
    if not backup.exists():
        backup.write_bytes(original.read_bytes())
    output.save(original, optimize=True)
    report = {"board": str(original.relative_to(WORK)), "boardSha256": digest(original),
              "backup": str(backup.relative_to(WORK)), "backupSha256": digest(backup),
              "strip": str(strip_path.relative_to(WORK)), "stripSha256": digest(strip_path),
              "cells": records}
    (WORK / f"boards/painted/{board_id}-row{args.row}-multipart-repair.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(f"Replaced {len(records)} painted cells in {board_id}")


if __name__ == "__main__":
    main()
