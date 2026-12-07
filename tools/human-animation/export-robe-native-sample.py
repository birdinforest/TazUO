"""Export the painted 0x201D side-walk sample from its native RGBA board."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x201D-native-4x-v2"
BOARD = WORK / "boards/painted/0x201D-g00-d2.png"
OLD_PLAN = ROOT / "art/human-animation/equipment-0x201D-painted-v1/board-plan.json"
LAYOUT = 1024
COLS = 4
ROWS = 3
POSE_DENSITY = 5
ANCHOR_IN_CELL = (128, 292)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rnd(number: float) -> int:
    return math.floor(number + 0.5)


def clean_alpha(rgba: np.ndarray) -> np.ndarray:
    """Keep the board's own soft silhouette and remove only isolated debris."""
    alpha = rgba[:, :, 3]
    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        (alpha > 8).astype(np.uint8), 8
    )
    if count < 2:
        raise ValueError("Empty painted cell")
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    component = (labels == largest).astype(np.uint8)
    if stats[largest, cv2.CC_STAT_AREA] < 10_000:
        raise ValueError("Painted component too small")
    keep = cv2.dilate(component, np.ones((5, 5), np.uint8)) > 0
    result = rgba.copy()
    result[:, :, 3][~keep] = 0
    result[:, :, :3][result[:, :, 3] == 0] = 0
    return result


def alpha_lanczos(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    # Pillow's RGBa mode stores associated color, so RGB and alpha are
    # resampled together before returning to straight RGBA PNG.
    result = image.convert("RGBa").resize(size, Image.Resampling.LANCZOS).convert("RGBA")
    pixels = np.array(result)
    pixels[:, :, :3][pixels[:, :, 3] == 0] = 0
    return Image.fromarray(pixels, "RGBA")


def main() -> None:
    board = Image.open(BOARD)
    if board.mode != "RGBA" or board.size[0] != board.size[1]:
        raise ValueError("Painted board must be square transparent RGBA")
    if any(board.getpixel(point)[3] for point in
           [(0, 0), (board.width - 1, 0), (0, board.height - 1),
            (board.width - 1, board.height - 1)]):
        raise ValueError("Painted board corners must be transparent")
    scale = board.width / LAYOUT
    density = POSE_DENSITY * scale
    if density <= 4:
        raise ValueError("Native density must exceed output density")
    board_array = np.array(board)
    old = json.loads(OLD_PLAN.read_text())
    cells = {cell["frame"]: cell for entry in old["boards"] for cell in entry["cells"]
             if cell["group"] == 0 and cell["direction"] == 2}
    frames = []
    for frame in range(10):
        cell = cells[frame]
        col, row = frame % COLS, frame // COLS
        x0, x1 = rnd(col * board.width / COLS), rnd((col + 1) * board.width / COLS)
        y0, y1 = rnd(row * board.height / ROWS), rnd((row + 1) * board.height / ROWS)
        slot = clean_alpha(board_array[y0:y1, x0:x1])
        visible = np.argwhere(slot[:, :, 3] > 0)
        left = max(0, int(visible[:, 1].min()) - 3)
        top = max(0, int(visible[:, 0].min()) - 3)
        right = min(slot.shape[1], int(visible[:, 1].max()) + 4)
        bottom = min(slot.shape[0], int(visible[:, 0].max()) + 4)
        if min(left, top, slot.shape[1] - right, slot.shape[0] - bottom) < 3:
            raise ValueError(f"Frame {frame} touches its slot")
        native = Image.fromarray(slot[top:bottom, left:right], "RGBA")
        native_left, native_top = x0 + left, y0 + top
        anchor_x = (col * LAYOUT / COLS + ANCHOR_IN_CELL[0]) * scale
        anchor_y = (row * LAYOUT / ROWS + ANCHOR_IN_CELL[1]) * scale
        size4 = (rnd(native.width * 4 / density), rnd(native.height * 4 / density))
        center4 = (rnd((anchor_x - native_left) * 4 / density),
                   rnd((anchor_y - native_top) * 4 / density - size4[1]))
        name = f"0x201D-g00-d2-f{frame:02d}.png"
        native_path = WORK / "stages/native/group-00/direction-2" / name
        four_path = WORK / "0x201D/frames-4x/group-00/direction-2" / name
        for path in (native_path, four_path):
            path.parent.mkdir(parents=True, exist_ok=True)
        native.save(native_path, optimize=True)
        alpha_lanczos(native, size4).save(four_path, optimize=True)
        frames.append({
            "graphic": "0x201D", "group": 0, "direction": 2, "frame": frame,
            "source": cell["sourceFile"], "sourceSha256": cell["sourceSha256"],
            "sourceSize": [cell["width"], cell["height"]],
            "sourceCenter": [cell["centerX"], cell["centerY"]],
            "board": str(BOARD.relative_to(WORK)), "boardSha256": sha256(BOARD),
            "boardCell": [col, row], "nativeDensity": density,
            "nativeCrop": [native_left, native_top, native.width, native.height],
            "nativeFile": str(native_path.relative_to(WORK)),
            "nativeSha256": sha256(native_path),
            "4x": {"file": str(four_path.relative_to(WORK / "0x201D")),
                   "size": list(size4), "center": list(center4),
                   "sha256": sha256(four_path)},
        })
    manifest = {
        "assetVersion": "2.0.0-native-board-sample.1",
        "graphic": "0x201D", "runtimeGraphic": "0x01A4",
        "animationId": "0x01A4", "preferredDensity": 4,
        "sampleOnly": True, "frameCount": len(frames),
        "method": "Native per-pose RGBA board; own painted silhouette; one associated-alpha Lanczos export",
        "frames": frames,
    }
    output = WORK / "0x201D/manifest-sample.json"
    output.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Exported {len(frames)} frames; native density {density:.3f}x; manifest {output}")


if __name__ == "__main__":
    main()
