"""Lay out every 0x1718 source pose in 4x4 source-locked painting boards."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw


GRAPHIC = "0x1718"
MASTER = "masters/0x1718-hat.png"
CELL_SIZE = 256
COLS = ROWS = 4


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(root: Path):
    source = root / "source"
    data = json.loads((source / "source-manifest.json").read_text())
    target, = [t for t in data["targets"] if t["graphic"] == GRAPHIC]
    if target["animationId"] != "0x0199" or len(target["frames"]) != 1050:
        raise ValueError("Unexpected hat source manifest")
    if not (root / MASTER).is_file():
        raise FileNotFoundError(root / MASTER)
    boards = []
    for start in range(0, len(target["frames"]), COLS * ROWS):
        number = len(boards)
        board_id = f"{GRAPHIC}-paint-{number:03d}"
        image = Image.new("RGBA", (1024, 1024))
        drawing = ImageDraw.Draw(image)
        cells = []
        for index, frame in enumerate(target["frames"][start:start + COLS * ROWS]):
            source_path = source / frame["file"]
            with Image.open(source_path) as file:
                sprite = file.convert("RGBA")
            cell_x, cell_y = (index % COLS) * CELL_SIZE, (index // COLS) * CELL_SIZE
            width, height = sprite.width * 9, sprite.height * 9
            if width > CELL_SIZE - 20 or height > CELL_SIZE - 20:
                raise ValueError(f"Source frame too large for cell: {source_path}")
            x, y = cell_x + (CELL_SIZE - width) // 2, cell_y + (CELL_SIZE - height) // 2
            image.alpha_composite(sprite.resize((width, height), Image.Resampling.NEAREST), (x, y))
            # Faint crop dividers remain outside every sprite and are removed
            # when the painted board is cropped back to source geometry.
            drawing.rectangle((cell_x + 2, cell_y + 2, cell_x + CELL_SIZE - 3,
                               cell_y + CELL_SIZE - 3), outline=(72, 99, 125, 105), width=2)
            cells.append({"group": frame["group"], "direction": frame["direction"],
                          "frame": frame["frame"], "sourceFile": frame["file"],
                          "sourceSha256": sha(source_path), "width": sprite.width,
                          "height": sprite.height, "centerX": frame["centerX"],
                          "centerY": frame["centerY"], "crop": [x, y, width, height],
                          "cellIndex": index})
        path = root / "boards" / "source" / f"{board_id}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path, optimize=True)
        boards.append({"boardId": board_id, "sourceBoard": path.relative_to(root).as_posix(),
                       "sourceBoardSha256": sha(path),
                       "paintedBoard": f"boards/painted/{board_id}.png",
                       "cells": cells})
    plan = {"version": 2, "method": "画格动画帧", "graphic": GRAPHIC,
            "runtimeGraphic": "0x0199", "frameCount": len(target["frames"]),
            "boardCount": len(boards), "master": MASTER,
            "masterSha256": sha(root / MASTER), "grid": [4, 4],
            "sourceMagnification": 9, "boards": boards}
    (root / "board-plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    print(f"Planned {len(boards)} painted boards for {len(target['frames'])} hat frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    build(parser.parse_args().workspace)
