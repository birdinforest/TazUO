"""Pack source poses onto transparent 1024 boards at 4× crop size."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image


CANVAS = 1024
SCALE = 4


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pack(frames: list[dict], source_root: Path) -> list[list[dict]]:
    boards: list[list[dict]] = []
    cells: list[dict] = []
    x = y = row_h = 0
    for frame in frames:
        with Image.open(source_root / frame["file"]) as image:
            width, height = image.size
        cell_w, cell_h = width * SCALE, height * SCALE
        if cell_w > CANVAS or cell_h > CANVAS:
            raise ValueError(f"Frame exceeds the canvas: {frame['file']}")
        if x + cell_w > CANVAS:
            x = 0
            y += row_h
            row_h = 0
        if y + cell_h > CANVAS:
            boards.append(cells)
            cells = []
            x = y = row_h = 0
        cells.append({
            "group": frame["group"],
            "direction": frame["direction"],
            "frame": frame["frame"],
            "sourceFile": frame["file"],
            "sourceSha256": sha(source_root / frame["file"]),
            "width": width,
            "height": height,
            "centerX": frame["centerX"],
            "centerY": frame["centerY"],
            "crop": [x, y, cell_w, cell_h],
        })
        x += cell_w
        row_h = max(row_h, cell_h)
    if cells:
        boards.append(cells)
    return boards


def draw_board(cells: list[dict], source_root: Path, dest: Path) -> None:
    board = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    for cell in cells:
        with Image.open(source_root / cell["sourceFile"]) as image:
            sprite = image.convert("RGBA")
        scaled = sprite.resize((cell["crop"][2], cell["crop"][3]), Image.Resampling.NEAREST)
        board.alpha_composite(scaled, (cell["crop"][0], cell["crop"][1]))
    dest.parent.mkdir(parents=True, exist_ok=True)
    board.save(dest)


def build(workspace: Path, source_root: Path, graphic: str) -> None:
    manifest = json.loads((source_root / "source-manifest.json").read_text())
    target, = [item for item in manifest["targets"] if item["graphic"] == graphic]
    boards = pack(target["frames"], source_root)
    records = []
    for number, cells in enumerate(boards):
        board_id = f"{graphic}-board-{number:03d}"
        source_board = f"boards/source/{board_id}.png"
        draw_board(cells, source_root, workspace / source_board)
        for index, cell in enumerate(cells):
            cell["cellIndex"] = index
        records.append({
            "boardId": board_id,
            "sourceBoard": source_board,
            "sourceBoardSha256": sha(workspace / source_board),
            "paintedBoard": f"boards/painted/{board_id}.png",
            "cellCount": len(cells),
            "cells": cells,
        })
    plan = {
        "method": "画格动画帧",
        "graphic": graphic,
        "runtimeGraphic": target["animationId"],
        "animationId": target["animationId"],
        "canvas": [CANVAS, CANVAS],
        "cellScale": SCALE,
        "background": "transparent",
        "packing": "source-order row-major; each cell is that frame's crop times 4",
        "sourceRoot": source_root.as_posix(),
        "frameCount": len(target["frames"]),
        "boardCount": len(records),
        "boards": records,
    }
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "board-plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    print(f"{graphic}: {len(records)} boards, {len(target['frames'])} frames, runtime {target['animationId']}")
    print("cells per board:", ", ".join(str(item["cellCount"]) for item in records))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("source_root", type=Path)
    parser.add_argument("graphic")
    args = parser.parse_args()
    build(args.workspace, args.source_root, args.graphic)
