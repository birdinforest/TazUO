"""Plan per-pose native RGBA boards for equipment GraphID 0x13FF."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x13FF-native-4x-v2"
SOURCE = ROOT / "art/human-animation/equipment-0x201D-0x1718-0x13FF-v1/source"
OLD_PLAN = ROOT / "art/human-animation/equipment-0x13FF-painted-v1/board-plan.json"
SAMPLE_KEYS = {(0, 2, i) for i in range(10)}
CANVAS = 1024
COLS = ROWS = 3
POSE_DENSITY = 10


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    old = json.loads(OLD_PLAN.read_text())
    cells = sorted((c for board in old["boards"] for c in board["cells"]),
                   key=lambda c: (c["group"], c["direction"], c["frame"]))
    if len(cells) != 1050:
        raise ValueError("Expected 1050 source poses")
    transparent = []
    paintable = []
    for cell in cells:
        path = SOURCE / cell["sourceFile"]
        if digest(path) != cell["sourceSha256"]:
            raise ValueError(f"Source changed: {path}")
        if Image.open(path).getchannel("A").getbbox() is None:
            transparent.append({k: cell[k] for k in
                                ("group", "direction", "frame", "sourceFile",
                                 "sourceSha256", "width", "height", "centerX", "centerY")})
        elif (cell["group"], cell["direction"], cell["frame"]) not in SAMPLE_KEYS:
            paintable.append(cell)
    guide_dir = WORK / "boards/guides"
    guide_dir.mkdir(parents=True, exist_ok=True)
    boards = []
    for number, start in enumerate(range(0, len(paintable), COLS * ROWS)):
        board_id = f"0x13FF-board-{number:03d}"
        page = Image.new("RGBA", (CANVAS, CANVAS), "white")
        draw = ImageDraw.Draw(page)
        board_cells = []
        for index, cell in enumerate(paintable[start:start + COLS * ROWS]):
            col, row = index % COLS, index // COLS
            x0, x1 = round(col * CANVAS / COLS), round((col + 1) * CANVAS / COLS)
            y0, y1 = round(row * CANVAS / ROWS), round((row + 1) * CANVAS / ROWS)
            draw.rectangle((x0, y0, x1 - 1, y1 - 1), outline=(180, 200, 220))
            draw.text((x0 + 6, y0 + 5),
                      f"{index:02d} g{cell['group']:02d} d{cell['direction']} f{cell['frame']:02d}",
                      fill=(70, 90, 120))
            source = Image.open(SOURCE / cell["sourceFile"]).convert("RGBA")
            sprite = source.resize((source.width * POSE_DENSITY,
                                    source.height * POSE_DENSITY),
                                   Image.Resampling.NEAREST)
            if sprite.width > x1 - x0 - 20 or sprite.height > y1 - y0 - 20:
                raise ValueError(f"Pose too large for cell: {cell['sourceFile']}")
            left = x0 + ((x1 - x0) - sprite.width) // 2
            top = y0 + ((y1 - y0) - sprite.height) // 2
            page.alpha_composite(sprite, (left, top))
            board_cells.append({
                "cellIndex": index, "group": cell["group"],
                "direction": cell["direction"], "frame": cell["frame"],
                "sourceFile": cell["sourceFile"],
                "sourceSha256": cell["sourceSha256"],
                "width": cell["width"], "height": cell["height"],
                "centerX": cell["centerX"], "centerY": cell["centerY"],
                "guideCrop": [left, top, sprite.width, sprite.height],
                "guideAnchor": [left + cell["centerX"] * POSE_DENSITY,
                                top + (cell["height"] + cell["centerY"]) * POSE_DENSITY],
            })
        path = guide_dir / f"{board_id}.png"
        page.save(path)
        boards.append({"boardId": board_id,
                       "guide": str(path.relative_to(WORK)),
                       "guideSha256": digest(path),
                       "painted": f"boards/painted/{board_id}.png",
                       "cells": board_cells})
    plan = {"graphic": "0x13FF", "runtimeGraphic": "0x0273",
            "method": "native per-pose transparent RGBA board",
            "canvas": [CANVAS, CANVAS], "columns": COLS, "rows": ROWS,
            "guideDensity": POSE_DENSITY, "targetDensity": 4,
            "sourceFrameCount": len(cells), "paintableFrameCount": len(paintable),
            "sampleFrameCount": len(SAMPLE_KEYS),
            "transparentPlaceholders": transparent,
            "boardCount": len(boards), "boards": boards}
    (WORK / "board-plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    print(f"Planned {len(paintable)} frames on {len(boards)} boards; "
          f"{len(transparent)} transparent placeholders and 10 sample frames")


if __name__ == "__main__":
    main()
