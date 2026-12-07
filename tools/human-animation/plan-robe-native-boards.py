"""Lay out source poses for new transparent 0x201D native RGBA boards."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x201D-native-4x-v2"
SOURCE = ROOT / "art/human-animation/equipment-0x201D-0x1718-0x13FF-v1/source"
OLD_PLAN = ROOT / "art/human-animation/equipment-0x201D-painted-v1/board-plan.json"
SIDE_WALK = {(0, 2, frame) for frame in range(10)}
CANVAS = 1024
COLS = ROWS = 3
POSE_DENSITY = 4.5


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    old = json.loads(OLD_PLAN.read_text())
    source_cells = sorted(
        (cell for board in old["boards"] for cell in board["cells"]
         if (cell["group"], cell["direction"], cell["frame"]) not in SIDE_WALK),
        key=lambda c: (c["group"], c["direction"], c["frame"]),
    )
    if len(source_cells) != 1040:
        raise ValueError("Expected 1040 remaining source poses")
    guides = WORK / "boards/guides"
    guides.mkdir(parents=True, exist_ok=True)
    boards = []
    for number, start in enumerate(range(0, len(source_cells), COLS * ROWS)):
        board_id = f"0x201D-board-{number:03d}"
        page = Image.new("RGBA", (CANVAS, CANVAS), "white")
        draw = ImageDraw.Draw(page)
        cells = []
        for index, source in enumerate(source_cells[start:start + COLS * ROWS]):
            col, row = index % COLS, index // COLS
            x0 = round(col * CANVAS / COLS)
            x1 = round((col + 1) * CANVAS / COLS)
            y0 = round(row * CANVAS / ROWS)
            y1 = round((row + 1) * CANVAS / ROWS)
            draw.rectangle((x0, y0, x1 - 1, y1 - 1), outline=(180, 200, 220))
            draw.text((x0 + 6, y0 + 5), f"{index:02d}", fill=(70, 90, 120))
            path = SOURCE / source["sourceFile"]
            sprite = Image.open(path).convert("RGBA")
            size = (round(sprite.width * POSE_DENSITY),
                    round(sprite.height * POSE_DENSITY))
            if size[0] > x1 - x0 - 18 or size[1] > y1 - y0 - 18:
                raise ValueError(f"Pose too large for native cell: {path}")
            sprite = sprite.resize(size, Image.Resampling.NEAREST)
            left = x0 + round(((x1 - x0) - size[0]) / 2)
            top = y0 + round(((y1 - y0) - size[1]) / 2)
            page.alpha_composite(sprite, (left, top))
            cells.append({
                "cellIndex": index, "group": source["group"],
                "direction": source["direction"], "frame": source["frame"],
                "sourceFile": source["sourceFile"], "sourceSha256": sha256(path),
                "sourceSize": [sprite.width / POSE_DENSITY,
                               sprite.height / POSE_DENSITY],
                "width": source["width"], "height": source["height"],
                "centerX": source["centerX"], "centerY": source["centerY"],
                "sourceGuideCrop": [left, top, *size],
                "guideAnchor": [left + source["centerX"] * POSE_DENSITY,
                                top + (source["height"] + source["centerY"]) * POSE_DENSITY],
            })
        guide = guides / f"{board_id}.png"
        page.save(guide)
        boards.append({"boardId": board_id, "guide": str(guide.relative_to(WORK)),
                       "guideSha256": sha256(guide),
                       "painted": f"boards/painted/{board_id}.png",
                       "cells": cells})
    plan = {"graphic": "0x201D", "runtimeGraphic": "0x01A4",
            "method": "native per-pose transparent RGBA board",
            "canvas": [CANVAS, CANVAS], "columns": COLS, "rows": ROWS,
            "guideDensity": POSE_DENSITY, "frameCount": len(source_cells),
            "boardCount": len(boards), "boards": boards}
    (WORK / "board-plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    print(f"Planned {len(source_cells)} frames in {len(boards)} native boards")


if __name__ == "__main__":
    main()
