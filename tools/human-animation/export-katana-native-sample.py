"""Export the 0x13FF side-walk sample from its painted RGBA cells."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x13FF-native-4x-v2"
SOURCE = ROOT / "art/human-animation/equipment-0x201D-0x1718-0x13FF-v1/source"
BOARD = WORK / "boards/painted/0x13FF-g00-d2.png"
NATIVE_WIDTH_SCALE = {8: 0.755}  # frame 08 was painted 35% too long
# Register the painted grip contact to the source pose's logical contact.
# These are 4x anchor deltas, not a source alpha mask or image-color blend.
ANCHOR_CORRECTIONS_4X = {
    0: (1, 8), 1: (-6, 5), 2: (-2, 6), 3: (6, 7),
    4: (-3, 3), 5: (-5, 2), 6: (-5, -3), 7: (-5, -4),
    8: (11, -4), 9: (-5, -4),
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rnd(number: float) -> int:
    return math.floor(number + 0.5)


def native_cell(slot: np.ndarray) -> tuple[Image.Image, tuple[int, int, int, int], list[int]]:
    alpha = slot[:, :, 3]
    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        (alpha > 8).astype(np.uint8), 8
    )
    if count < 2:
        raise ValueError("Empty painted cell")
    areas = sorted((int(stats[i, cv2.CC_STAT_AREA]) for i in range(1, count)),
                   reverse=True)
    if areas[0] < 500:
        raise ValueError("Suspiciously small painted component")
    keep_ids = [i for i in range(1, count)
                if stats[i, cv2.CC_STAT_AREA] >= max(80, areas[0] * 0.01)]
    keep = cv2.dilate(np.isin(labels, keep_ids).astype(np.uint8),
                      np.ones((5, 5), np.uint8)) > 0
    pixels = slot.copy()
    pixels[:, :, 3][~keep] = 0
    pixels[:, :, :3][pixels[:, :, 3] == 0] = 0
    yy, xx = np.where(pixels[:, :, 3] > 0)
    left, top = max(0, int(xx.min()) - 3), max(0, int(yy.min()) - 3)
    right = min(slot.shape[1], int(xx.max()) + 4)
    bottom = min(slot.shape[0], int(yy.max()) + 4)
    if min(left, top, slot.shape[1] - right, slot.shape[0] - bottom) < 5:
        raise ValueError("Painted contour touches cell border")
    return Image.fromarray(pixels[top:bottom, left:right], "RGBA"), \
        (left, top, right, bottom), areas


def alpha_lanczos(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    result = image.convert("RGBa").resize(size, Image.Resampling.LANCZOS).convert("RGBA")
    pixels = np.array(result)
    pixels[:, :, :3][pixels[:, :, 3] == 0] = 0
    return Image.fromarray(pixels, "RGBA")


def main() -> None:
    plan = json.loads((WORK / "sample-plan.json").read_text())
    board = Image.open(BOARD)
    if board.mode != "RGBA" or board.width != board.height:
        raise ValueError("Expected square painted RGBA board")
    if any(board.getpixel(point)[3] > 2 for point in
           [(0, 0), (board.width - 1, 0), (0, board.height - 1),
            (board.width - 1, board.height - 1)]):
        raise ValueError("Painted board has visible page in a corner")
    pixels = np.array(board)
    pixels[:, :, 3][pixels[:, :, 3] <= 2] = 0
    pixels[:, :, :3][pixels[:, :, 3] == 0] = 0
    adjusted = WORK / "boards/adjusted/0x13FF-g00-d2.png"
    adjusted.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels, "RGBA").save(adjusted, optimize=True)
    scale = board.width / plan["canvas"][0]
    density = plan["guideDensity"] * scale
    if density <= 4:
        raise ValueError("Native density must be above 4x")
    frames = []
    for cell in plan["cells"]:
        index = cell["cellIndex"]
        col, row = index % plan["columns"], index // plan["columns"]
        x0 = rnd(col * board.width / plan["columns"])
        x1 = rnd((col + 1) * board.width / plan["columns"])
        y0 = rnd(row * board.height / plan["rows"])
        y1 = rnd((row + 1) * board.height / plan["rows"])
        native, crop, areas = native_cell(pixels[y0:y1, x0:x1])
        left, top = x0 + crop[0], y0 + crop[1]
        original_native = native
        if cell["frame"] in NATIVE_WIDTH_SCALE:
            adjusted_width = rnd(native.width * NATIVE_WIDTH_SCALE[cell["frame"]])
            native = alpha_lanczos(native, (adjusted_width, native.height))
        anchor = [coordinate * scale for coordinate in cell["guideAnchor"]]
        size4 = (rnd(native.width * 4 / density),
                 rnd(native.height * 4 / density))
        center4 = (rnd((anchor[0] - left) * 4 / density),
                   rnd((anchor[1] - top) * 4 / density - size4[1]))
        correction = ANCHOR_CORRECTIONS_4X[cell["frame"]]
        center4 = (center4[0] + correction[0], center4[1] + correction[1])
        name = f"0x13FF-g00-d2-f{cell['frame']:02d}.png"
        native_path = WORK / "stages/native/group-00/direction-2" / name
        original_native_path = WORK / "stages/native-original/group-00/direction-2" / name
        four_path = WORK / "0x13FF/frames-4x/group-00/direction-2" / name
        native_path.parent.mkdir(parents=True, exist_ok=True)
        original_native_path.parent.mkdir(parents=True, exist_ok=True)
        four_path.parent.mkdir(parents=True, exist_ok=True)
        original_native.save(original_native_path, optimize=True)
        native.save(native_path, optimize=True)
        alpha_lanczos(native, size4).save(four_path, optimize=True)
        frames.append({
            "graphic": "0x13FF", "group": 0, "direction": 2,
            "frame": cell["frame"], "width": cell["width"],
            "height": cell["height"], "centerX": cell["centerX"],
            "centerY": cell["centerY"], "source": cell["sourceFile"],
            "sourceSha256": cell["sourceSha256"],
            "rawBoard": str(BOARD.relative_to(WORK)),
            "rawBoardSha256": digest(BOARD),
            "adjustedBoard": str(adjusted.relative_to(WORK)),
            "adjustedBoardSha256": digest(adjusted),
            "nativeDensity": density,
            "nativeCrop": [left, top, native.width, native.height],
            "nativeOriginalCrop": [left, top, original_native.width, original_native.height],
            "paintedComponentAreas": areas,
            "nativeOriginalFile": str(original_native_path.relative_to(WORK)),
            "nativeOriginalSha256": digest(original_native_path),
            "nativeWidthScale": NATIVE_WIDTH_SCALE.get(cell["frame"], 1),
            "anchorCorrection4x": list(correction),
            "nativeFile": str(native_path.relative_to(WORK)),
            "nativeSha256": digest(native_path),
            "4x": {"file": str(four_path.relative_to(WORK / "0x13FF")),
                   "size": list(size4), "center": list(center4),
                   "sha256": digest(four_path)},
        })
    manifest = {"graphic": "0x13FF", "runtimeGraphic": "0x0273",
                "assetVersion": "2.0.0-native-board-sample.1",
                "preferredDensity": 4, "sampleOnly": True,
                "frameCount": len(frames),
                "method": "native painted RGBA; own contour; one associated-alpha Lanczos to 4x",
                "frames": frames}
    (WORK / "0x13FF/manifest-sample.json").write_text(
        json.dumps(manifest, indent=2) + "\n")
    print(f"Exported {len(frames)} sample frames at native density {density:.3f}x")


if __name__ == "__main__":
    main()
