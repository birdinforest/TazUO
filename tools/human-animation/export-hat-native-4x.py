"""Export 0x1718 from native painted cells to independent 4x runtime frames."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


GRAPHIC = "0x1718"
BOARD_LAYOUT = 1024
SLOT = 256
SOURCE_DENSITY = 9


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rounded(value: float) -> int:
    return math.floor(value + 0.5)


def largest_component(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        mask.astype(np.uint8), 8
    )
    if count < 2:
        raise ValueError("No painted component")
    component = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return (labels == component).astype(np.uint8), stats[component]


def mat_white_cell(rgb: np.ndarray, cell: dict, scale: float) -> np.ndarray:
    """Use the painted colors at native size to recover the soft silhouette."""
    height, width = rgb.shape[:2]
    x, y, crop_width, crop_height = cell["crop"]
    sx, sy = x // SLOT, y // SLOT
    local_x = x * scale - rounded(sx * SLOT * scale)
    local_y = y * scale - rounded(sy * SLOT * scale)
    left = max(10, rounded(local_x) - 25)
    top = max(10, rounded(local_y) - 25)
    right = min(width - 10, rounded(local_x + crop_width * scale) + 25)
    bottom = min(height - 10, rounded(local_y + crop_height * scale) + 25)
    if right <= left or bottom <= top:
        raise ValueError("Invalid painted cell bounds")

    mask = np.full((height, width), cv2.GC_PR_BGD, np.uint8)
    mask[:10, :] = mask[-10:, :] = cv2.GC_BGD
    mask[:, :10] = mask[:, -10:] = cv2.GC_BGD
    mask[top:bottom, left:right] = cv2.GC_PR_FGD
    bright = np.max(rgb, axis=2)
    core = bright[top:bottom, left:right] < 180
    mask[top:bottom, left:right][core] = cv2.GC_FGD
    if not np.any(core):
        raise ValueError("No foreground seed in painted cell")
    cv2.grabCut(
        rgb[:, :, ::-1].copy(), mask, None,
        np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64),
        5, cv2.GC_INIT_WITH_MASK,
    )
    foreground, _ = largest_component(
        (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
    )
    return cv2.GaussianBlur(foreground.astype(np.float32), (3, 3), 0.6)


def mat_transparent_cell(alpha: np.ndarray) -> np.ndarray:
    """Retain the drawn alpha, removing disconnected board noise only."""
    foreground, _ = largest_component(alpha > 32)
    surround = cv2.dilate(foreground, np.ones((3, 3), np.uint8))
    return (alpha.astype(np.float32) / 255) * surround


def process_cell(board: np.ndarray, cell: dict, scale: float, white_board: bool):
    x, y, crop_width, crop_height = cell["crop"]
    sx, sy = x // SLOT, y // SLOT
    left = rounded(sx * SLOT * scale)
    top = rounded(sy * SLOT * scale)
    right = rounded((sx + 1) * SLOT * scale)
    bottom = rounded((sy + 1) * SLOT * scale)
    slot = board[top:bottom, left:right]
    rgb = slot[:, :, :3].copy()
    alpha = (mat_white_cell(rgb, cell, scale) if white_board
             else mat_transparent_cell(slot[:, :, 3]))
    foreground, bounds = largest_component(alpha > 0.125)
    area = int(bounds[cv2.CC_STAT_AREA])
    if area < 5000 or area > 50000:
        raise ValueError(f"Suspicious painted area {area} for {cell['cellIndex']}")
    bx, by, bw, bh = [int(v) for v in bounds[:4]]
    if bx < 3 or by < 3 or bx + bw > slot.shape[1] - 3 or by + bh > slot.shape[0] - 3:
        raise ValueError(f"Painted contour touches slot border: {cell['cellIndex']}")
    padding = 4
    box = (max(0, bx - padding), max(0, by - padding),
           min(slot.shape[1], bx + bw + padding),
           min(slot.shape[0], by + bh + padding))
    mat = np.zeros_like(alpha)
    mat[foreground.astype(bool)] = alpha[foreground.astype(bool)]
    # Keep the one-pixel soft fringe from the painted image, including the
    # edge of the recovered white-board silhouette.
    mat = np.maximum(mat, alpha * cv2.dilate(foreground, np.ones((3, 3), np.uint8)))
    rgba = np.dstack((rgb, np.clip(mat * 255, 0, 255).astype(np.uint8)))
    native = Image.fromarray(rgba[box[1]:box[3], box[0]:box[2]], "RGBA")
    absolute_left, absolute_top = left + box[0], top + box[1]
    return native, (absolute_left, absolute_top), area


def export(source: Path, destination: Path) -> None:
    plan = json.loads((source / "board-plan.json").read_text())
    log = json.loads((source / "generation-log.json").read_text())
    old = json.loads((source / GRAPHIC / "manifest.json").read_text())
    old_by_key = {(f["group"], f["direction"], f["frame"]): f
                  for f in old["frames"]}
    log_by_board = {b["boardId"]: b for b in log["boards"]}
    output = destination / GRAPHIC
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")
    output.mkdir(parents=True)
    rows = []
    board_modes = {}
    for board_entry in plan["boards"]:
        board_path = source / board_entry["paintedBoard"]
        board_sha = digest(board_path)
        if board_sha != log_by_board[board_entry["boardId"]]["paintedSha256"]:
            raise ValueError(f"Painted board changed: {board_path}")
        board = np.asarray(Image.open(board_path).convert("RGBA"))
        if board.shape[0] != board.shape[1]:
            raise ValueError(f"Painted board not square: {board_path}")
        scale = board.shape[0] / BOARD_LAYOUT
        density = SOURCE_DENSITY * scale
        background = board[20:40, 20:40]
        white_board = (np.median(background[:, :, 3]) > 50 and
                       np.median(background[:, :, :3]) > 220)
        board_modes[board_entry["boardId"]] = "native-color-matte" if white_board else "native-alpha"
        for cell in board_entry["cells"]:
            key = cell["group"], cell["direction"], cell["frame"]
            baseline = old_by_key[key]
            if digest(source / "source" / cell["sourceFile"]) != cell["sourceSha256"]:
                raise ValueError(f"Source frame changed: {key}")
            native, (native_left, native_top), area = process_cell(
                board, cell, scale, white_board
            )
            x, y, _, _ = cell["crop"]
            logical_left = -cell["centerX"] + (native_left - x * scale) / density
            logical_top = -(cell["height"] + cell["centerY"]) + (native_top - y * scale) / density
            size4 = (rounded(native.width * 4 / density),
                     rounded(native.height * 4 / density))
            center4 = (rounded(-logical_left * 4),
                       rounded(-logical_top * 4 - size4[1]))
            group, direction, frame = key
            name = f"{GRAPHIC}-g{group:02d}-d{direction}-f{frame:02d}.png"
            folder = f"group-{group:02d}/direction-{direction}"
            native_path = destination / "stages/native" / folder / name
            four_path = output / "frames-4x" / folder / name
            two_path = output / "frames-2x" / folder / name
            for path in (native_path, four_path, two_path):
                path.parent.mkdir(parents=True, exist_ok=True)
            native.save(native_path, optimize=True)
            native.resize(size4, Image.Resampling.LANCZOS).save(four_path, optimize=True)
            shutil.copy2(source / GRAPHIC / baseline["2x"]["file"], two_path)
            rows.append({
                "graphic": GRAPHIC, "group": group, "direction": direction,
                "frame": frame, "width": cell["width"], "height": cell["height"],
                "centerX": cell["centerX"], "centerY": cell["centerY"],
                "board": board_entry["paintedBoard"], "boardSha256": board_sha,
                "sourceSha256": cell["sourceSha256"], "boardMode": board_modes[board_entry["boardId"]],
                "nativeCrop": [native_left, native_top, native.width, native.height],
                "nativeFile": str(native_path.relative_to(destination)),
                "nativeSha256": digest(native_path), "paintedArea": area,
                "2x": {"file": str(two_path.relative_to(output)),
                       "size": baseline["2x"]["size"], "center": baseline["2x"]["center"]},
                "4x": {"file": str(four_path.relative_to(output)),
                       "size": list(size4), "center": list(center4),
                       "sha256": digest(four_path)},
            })
    rows.sort(key=lambda f: (f["group"], f["direction"], f["frame"]))
    if len(rows) != 1050 or len({(f["group"], f["direction"], f["frame"]) for f in rows}) != 1050:
        raise ValueError("Expected all 1050 unique hat frames")
    manifest = {
        "assetVersion": "3.0.0-native-board-lanczos-4x.1",
        "graphic": GRAPHIC, "runtimeGraphic": "0x0199", "animationId": "0x0199",
        "preferredDensity": 4, "frameCount": len(rows),
        "exportMethod": "Native painted RGBA/cell color matte; full painted contour; one alpha-aware Lanczos downsample to 4x",
        "fallback2x": "Existing painted-v2 2x frames for compatibility",
        "boardModes": board_modes, "frames": rows,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Exported {len(rows)} native/4x/2x hat frames; "
          f"{sum(m == 'native-color-matte' for m in board_modes.values())} color-matted boards")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export(args.source, args.destination)
