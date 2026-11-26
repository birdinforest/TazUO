"""Arrange every remaining unique 0x003D pose into source-locked paint boards."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image


GRAPHIC = "0x003D"
ALREADY_PAINTED = {(0, 2), (19, 2)}


def layout_for(width: int):
    if width > 350:
        return "single", 1
    if width > 260:
        return "vertical", 2
    return "grid", 4


def placement(layout: str, index: int, width: int, height: int):
    if layout == "single":
        box_x, box_y, box_w, box_h = 0, 0, 1024, 1024
    elif layout == "vertical":
        box_x, box_y, box_w, box_h = 0, index * 512, 1024, 512
    else:
        box_x, box_y, box_w, box_h = (index % 2) * 512, (index // 2) * 512, 512, 512
    scale = min((box_w - 48) / width, (box_h - 48) / height)
    pw, ph = round(width * scale), round(height * scale)
    return [box_x + (box_w - pw) // 2, box_y + (box_h - ph) // 2, pw, ph]


def main(workspace: Path, output: Path):
    source_dir = workspace / "source"
    manifest = json.loads((source_dir / "source-manifest.json").read_text())
    target = next(t for t in manifest["targets"] if t["graphic"] == GRAPHIC)
    remaining = [f for f in target["frames"]
                 if (f["group"], f["direction"]) not in ALREADY_PAINTED]
    assert len(remaining) == 435
    board_list = []
    current = []
    current_layout = None

    def finish():
        nonlocal current, current_layout
        if not current:
            return
        number = len(board_list)
        name = f"0x003D-board-{number:03d}"
        sheet = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        cells = []
        for index, frame in enumerate(current):
            source_path = source_dir / frame["file"]
            with Image.open(source_path) as file:
                original = file.convert("RGBA")
            x, y, pw, ph = placement(current_layout, index, original.width, original.height)
            sheet.alpha_composite(original.resize((pw, ph), Image.Resampling.NEAREST), (x, y))
            cells.append({
                "graphic": GRAPHIC, "group": frame["group"],
                "direction": frame["direction"], "frame": frame["frame"],
                "sourceFile": frame["file"],
                "sourceSha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
                "width": original.width, "height": original.height,
                "centerX": frame["centerX"], "centerY": frame["centerY"],
                "cellIndex": index, "crop": [x, y, pw, ph],
            })
        path = output / "boards/source" / f"{name}-source.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(path)
        board_list.append({"boardId": name, "layout": current_layout,
                           "sourceBoard": str(path.relative_to(output)),
                           "paintedBoard": f"boards/painted/{name}-painted.png",
                           "cells": cells})
        current = []
        current_layout = None

    for frame in remaining:
        layout, capacity = layout_for(frame["width"])
        if current and (layout != current_layout or len(current) == capacity):
            finish()
        current_layout = layout
        current.append(frame)
    finish()
    assert sum(len(board["cells"]) for board in board_list) == len(remaining)
    plan = {"version": 1, "graphic": GRAPHIC, "frameCount": len(remaining),
            "boardCount": len(board_list), "boards": board_list}
    (output / "0x003D-board-plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    counts = {layout: sum(b["layout"] == layout for b in board_list)
              for layout in ("grid", "vertical", "single")}
    print(len(remaining), "frames", len(board_list), "boards", counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.workspace, args.output)
