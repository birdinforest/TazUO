"""Apply the approved 0x003D standing thigh repaint and local alpha exception."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil

import cv2
import numpy as np
from PIL import Image, ImageDraw


GRAPHIC = "0x003D"
BOARD = "0x003D-board-010"
FRAME = "0x003D-g01-d2-f00.png"
POLYGON_4X = [(250, 344), (273, 308), (328, 286), (387, 292),
              (435, 316), (449, 355), (440, 394), (405, 429),
              (359, 449), (295, 452), (265, 430)]


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def repair(workspace: Path, output: Path):
    plan = json.loads((output / "0x003D-board-plan.json").read_text())
    board = next(entry for entry in plan["boards"] if entry["boardId"] == BOARD)
    cell = next(entry for entry in board["cells"] if
                (entry["group"], entry["direction"], entry["frame"]) == (1, 2, 0))
    assert cell["cellIndex"] == 2 and cell["crop"] == [24, 598, 464, 340]
    assert (cell["width"], cell["height"]) == (191, 140)
    old_board = output / "boards/rejected/0x003D-board-010-v1.png"
    painted_board = output / board["paintedBoard"]
    old_board.parent.mkdir(parents=True, exist_ok=True)
    if not old_board.exists():
        shutil.copy2(painted_board, old_board)
    candidate = output / "boards/repair-inputs/0x003D-board-010-thigh-imagegen.png"
    if not candidate.is_file():
        raise FileNotFoundError(candidate)

    original_frames = output / "versions/pre-thigh-repair"
    original_frames.mkdir(parents=True, exist_ok=True)
    for density in (2, 4):
        current = output / GRAPHIC / f"frames-{density}x/group-01/direction-2" / FRAME
        archive = original_frames / f"{GRAPHIC}-g01-d2-f00-{density}x.png"
        if not archive.exists():
            shutil.copy2(current, archive)

    # Normalize the whole board exactly as the baker does. Only this cell's
    # RGB changes; the other three cells retain their prior normalized pixels.
    with Image.open(old_board) as file:
        base = file.convert("RGBA").resize((1024, 1024), Image.Resampling.LANCZOS)
    with Image.open(candidate) as file:
        repainted = file.convert("RGBA").resize((1024, 1024), Image.Resampling.LANCZOS)
    x, y, width, height = cell["crop"]
    base.paste(repainted.crop((x, y, x + width, y + height)), (x, y))
    base.save(painted_board)

    source = workspace / "source" / cell["sourceFile"]
    with Image.open(source) as file:
        original = file.convert("RGBA")
    art = np.asarray(base.crop((x, y, x + width, y + height)).resize(
        (original.width * 4, original.height * 4), Image.Resampling.LANCZOS))
    source_alpha = np.asarray(original.getchannel("A").resize(
        (original.width * 4, original.height * 4), Image.Resampling.NEAREST))
    bounds = np.zeros(art.shape[:2], np.uint8)
    cv2.fillPoly(bounds, [np.array(POLYGON_4X, np.int32)], 255)
    extra = np.where((source_alpha == 0) & (art[..., 3] >= 80) & (bounds > 0),
                     art[..., 3], 0).astype(np.uint8)
    assert np.count_nonzero(extra) > 1500
    assert not np.any(extra[source_alpha != 0])
    mask_path = output / "mask-exceptions" / FRAME
    mask_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(extra, "L").save(mask_path)

    # A portable two-panel preview uses the same 4x composition as the baker.
    from importlib import import_module
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    compose = import_module("bake-dragon-side-motion").compose_flight
    hd4, _ = compose(art, original)
    added = extra > 0
    hd4[added, :3] = art[added, :3]
    hd4[added, 3] = extra[added]
    after = Image.fromarray(hd4).resize(
        (original.width * 2, original.height * 2), Image.Resampling.BOX)
    with Image.open(original_frames / f"{GRAPHIC}-g01-d2-f00-2x.png") as file:
        before = file.convert("RGBA")
    panel = Image.new("RGBA", (before.width * 2, before.height + 40), "#26313c")
    panel.alpha_composite(before, (0, 40))
    panel.alpha_composite(after, (before.width, 40))
    draw = ImageDraw.Draw(panel)
    draw.text((8, 10), "BEFORE: source mask clipped thigh", fill="white")
    draw.text((before.width + 8, 10), "AFTER: local thigh repair", fill="white")
    panel.convert("RGB").save(output / "0x003D-standing-d2-thigh-before-after.png")

    ys, xs = np.where(added)
    report = {"graphic": GRAPHIC, "group": 1, "direction": 2, "frame": 0,
              "source": cell["sourceFile"], "board": board["paintedBoard"],
              "candidate": str(candidate.relative_to(output)),
              "originalBoard": str(old_board.relative_to(output)),
              "maskException": str(mask_path.relative_to(output)),
              "polygon4x": POLYGON_4X, "added4xPixels": int(len(xs)),
              "bounds4x": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
              "sourceSha256": sha(source), "candidateSha256": sha(candidate),
              "paintedBoardSha256": sha(painted_board), "maskSha256": sha(mask_path)}
    (output / "0x003D-standing-d2-thigh-repair.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(f"Repaired {GRAPHIC} standing direction 2; added {len(xs)} 4x mask pixels")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    repair(args.workspace, args.output)
