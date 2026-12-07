"""Export all 0x13FF poses from their own native painted RGBA board cells."""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x13FF-native-4x-v2"
SOURCE = ROOT / "art/human-animation/equipment-0x201D-0x1718-0x13FF-v1/source"
FALLBACK = ROOT / "art/human-animation/equipment-0x13FF-painted-v1/0x13FF"
GRAPHIC = "0x13FF"
BOARD_SIZE = 1254
GUIDE_SIZE = 1024
GUIDE_DENSITY = 10
DENSITY = GUIDE_DENSITY * BOARD_SIZE / GUIDE_SIZE
SOFT_BRIDGE_CLEANUP = {(18, 4, 3), (21, 0, 1)}


def rnd(value: float) -> int:
    return math.floor(value + 0.5)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def alpha_lanczos(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    result = image.convert("RGBa").resize(size, Image.Resampling.LANCZOS).convert("RGBA")
    pixels = np.array(result)
    pixels[:, :, :3][pixels[:, :, 3] == 0] = 0
    return Image.fromarray(pixels, "RGBA")


def paint_crop(board: np.ndarray, cell: dict, columns: int, rows: int):
    index = cell["cellIndex"]
    col, row = index % columns, index // columns
    x0, x1 = rnd(col * BOARD_SIZE / columns), rnd((col + 1) * BOARD_SIZE / columns)
    y0, y1 = rnd(row * BOARD_SIZE / rows), rnd((row + 1) * BOARD_SIZE / rows)
    slot = board[y0:y1, x0:x1].copy()
    key = (cell["group"], cell["direction"], cell["frame"])
    if key in SOFT_BRIDGE_CLEANUP:
        # Two painted pieces are visibly separated, but a faint alpha fringe
        # bridges them at <= 16/255. Remove that fringe on this painted cell.
        slot[:, :, 3][slot[:, :, 3] <= 16] = 0
    alpha = slot[:, :, 3]
    count, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 8).astype(np.uint8), 8)
    if count < 2:
        raise ValueError(f"Empty painted cell {cell}")
    areas = sorted((int(stats[i, cv2.CC_STAT_AREA]) for i in range(1, count)), reverse=True)
    if areas[0] < 200:
        raise ValueError(f"Painted cell has no significant form: {cell}")
    kept = [i for i in range(1, count)
            if stats[i, cv2.CC_STAT_AREA] >= max(50, areas[0] * 0.005)]
    mask = cv2.dilate(np.isin(labels, kept).astype(np.uint8),
                      np.ones((5, 5), np.uint8)) > 0
    slot[:, :, 3][~mask] = 0
    slot[:, :, 3][slot[:, :, 3] <= 2] = 0
    slot[:, :, :3][slot[:, :, 3] == 0] = 0
    yy, xx = np.where(slot[:, :, 3] > 0)
    left, top = max(0, int(xx.min()) - 3), max(0, int(yy.min()) - 3)
    right = min(slot.shape[1], int(xx.max()) + 4)
    bottom = min(slot.shape[0], int(yy.max()) + 4)
    if min(left, top, slot.shape[1] - right, slot.shape[0] - bottom) < 5:
        raise ValueError(f"Painted contour touches cell border: {cell}")
    native = Image.fromarray(slot[top:bottom, left:right], "RGBA")
    visual = (int(xx.min()) + x0, int(yy.min()) + y0,
              int(xx.max()) + x0 + 1, int(yy.max()) + y0 + 1)
    return native, (x0 + left, y0 + top, native.width, native.height), visual, areas


def source_visual(cell: dict):
    source_path = SOURCE / cell["sourceFile"]
    if digest(source_path) != cell["sourceSha256"]:
        raise ValueError(f"Source changed: {source_path}")
    source = Image.open(source_path).convert("RGBA")
    alpha = np.array(source)[:, :, 3]
    yy, xx = np.where(alpha > 0)
    if len(xx) == 0:
        raise ValueError(f"Painted source frame is transparent: {source_path}")
    return ((int(xx.min()) + int(xx.max()) + 1) / 2,
            (int(yy.min()) + int(yy.max()) + 1) / 2)


def save_frame(cell: dict, board_path: Path, board_pixels: np.ndarray,
               columns: int, rows: int, board_sha: str) -> dict:
    group, direction, number = cell["group"], cell["direction"], cell["frame"]
    name = f"{GRAPHIC}-g{group:02d}-d{direction}-f{number:02d}.png"
    native, crop, visual, areas = paint_crop(board_pixels, cell, columns, rows)
    original_native = native
    painted_ratio = [
        (visual[2] - visual[0]) / (cell["width"] * DENSITY),
        (visual[3] - visual[1]) / (cell["height"] * DENSITY),
    ]
    native_scale = [min(1.0, 1.3 / painted_ratio[0]) if painted_ratio[0] > 1.6 else 1.0,
                    min(1.0, 1.3 / painted_ratio[1]) if painted_ratio[1] > 1.6 else 1.0]
    if (group, direction, number) == (0, 2, 8):
        # The representative side sample shows this one painted blade longer
        # than the neighboring poses. Retain its art and narrow it natively.
        native_scale[0] = 0.755
    if native_scale != [1.0, 1.0]:
        native = alpha_lanczos(native, (max(1, rnd(native.width * native_scale[0])),
                                         max(1, rnd(native.height * native_scale[1]))))
    # The source is used only for registration to its logical pose, never as
    # a color source or hard alpha mask for the finished frame.
    source_cx, source_cy = source_visual(cell)
    if "guideCrop" in cell:
        guide_left, guide_top, _, _ = cell["guideCrop"]
    else:
        guide_left = cell["guideAnchor"][0] - cell["centerX"] * GUIDE_DENSITY
        guide_top = cell["guideAnchor"][1] - (cell["height"] + cell["centerY"]) * GUIDE_DENSITY
    expected_cx = (guide_left + source_cx * GUIDE_DENSITY) * BOARD_SIZE / GUIDE_SIZE
    expected_cy = (guide_top + source_cy * GUIDE_DENSITY) * BOARD_SIZE / GUIDE_SIZE
    painted_cx = (visual[0] + visual[2]) / 2
    painted_cy = (visual[1] + visual[3]) / 2
    registration = [expected_cx - painted_cx, expected_cy - painted_cy]
    anchor = [v * BOARD_SIZE / GUIDE_SIZE for v in cell["guideAnchor"]]
    logical_left = crop[0] + (crop[2] - native.width) / 2 + registration[0]
    logical_top = crop[1] + (crop[3] - native.height) / 2 + registration[1]
    size4 = [max(1, rnd(native.width * 4 / DENSITY)),
             max(1, rnd(native.height * 4 / DENSITY))]
    center4 = [rnd((anchor[0] - logical_left) * 4 / DENSITY),
               rnd((anchor[1] - logical_top) * 4 / DENSITY - size4[1])]
    native_original_path = WORK / f"stages/native-original/group-{group:02d}/direction-{direction}/{name}"
    native_path = WORK / f"stages/native/group-{group:02d}/direction-{direction}/{name}"
    four_path = WORK / GRAPHIC / f"frames-4x/group-{group:02d}/direction-{direction}/{name}"
    two_path = WORK / GRAPHIC / f"frames-2x/group-{group:02d}/direction-{direction}/{name}"
    fallback_path = FALLBACK / f"frames-2x/group-{group:02d}/direction-{direction}/{name}"
    for path in (native_original_path, native_path, four_path, two_path):
        path.parent.mkdir(parents=True, exist_ok=True)
    original_native.save(native_original_path, optimize=True)
    native.save(native_path, optimize=True)
    alpha_lanczos(native, tuple(size4)).save(four_path, optimize=True)
    with Image.open(fallback_path) as fallback:
        if fallback.mode != "RGBA" or fallback.size != (cell["width"] * 2, cell["height"] * 2):
            raise ValueError(f"Invalid 2x fallback: {fallback_path}")
    shutil.copy2(fallback_path, two_path)
    return {
        "graphic": GRAPHIC, "group": group, "direction": direction,
        "frame": number, "width": cell["width"], "height": cell["height"],
        "centerX": cell["centerX"], "centerY": cell["centerY"],
        "source": cell["sourceFile"], "sourceSha256": cell["sourceSha256"],
        "board": str(board_path.relative_to(WORK)), "boardSha256": board_sha,
        "boardCell": cell["cellIndex"], "boardGrid": [columns, rows],
        "paintedComponentAreas": areas, "paintedToSourceExtent": painted_ratio,
        "paintedAlphaCleanupThreshold": 16 if (group, direction, number) in SOFT_BRIDGE_CLEANUP else 2,
        "nativeOriginalCrop": list(crop), "nativeScale": native_scale,
        "registrationNativePx": registration, "nativeDensity": DENSITY,
        "nativeOriginalFile": str(native_original_path.relative_to(WORK)),
        "nativeOriginalSha256": digest(native_original_path),
        "nativeFile": str(native_path.relative_to(WORK)),
        "nativeSha256": digest(native_path),
        "2x": {"file": str(two_path.relative_to(WORK / GRAPHIC)),
               "size": [cell["width"] * 2, cell["height"] * 2],
               "center": [cell["centerX"] * 2, cell["centerY"] * 2],
               "sha256": digest(two_path), "mode": "compatibility-fallback-from-v1"},
        "4x": {"file": str(four_path.relative_to(WORK / GRAPHIC)),
               "size": size4, "center": center4, "sha256": digest(four_path)},
    }


def transparent_frame(cell: dict) -> dict:
    group, direction, number = cell["group"], cell["direction"], cell["frame"]
    name = f"{GRAPHIC}-g{group:02d}-d{direction}-f{number:02d}.png"
    variants = {}
    for density in (2, 4):
        path = WORK / GRAPHIC / f"frames-{density}x/group-{group:02d}/direction-{direction}/{name}"
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (density, density), (0, 0, 0, 0)).save(path, optimize=True)
        variants[f"{density}x"] = {"file": str(path.relative_to(WORK / GRAPHIC)),
                                   "size": [density, density], "center": [0, 0],
                                   "sha256": digest(path)}
    return {"graphic": GRAPHIC, "group": group, "direction": direction,
            "frame": number, "width": 1, "height": 1, "centerX": 0, "centerY": 0,
            "source": cell["sourceFile"], "sourceSha256": cell["sourceSha256"],
            "board": None, "boardMode": "source-transparent-placeholder", **variants}


def main() -> None:
    plan = json.loads((WORK / "board-plan.json").read_text())
    sample = json.loads((WORK / "sample-plan.json").read_text())
    if plan["sourceFrameCount"] != 1050 or plan["paintableFrameCount"] != 1034:
        raise ValueError("Unexpected plan coverage")
    frames = []
    groups = [(WORK / "boards/painted/0x13FF-g00-d2.png", sample["cells"], 3, 4)]
    groups.extend((WORK / board["painted"], board["cells"], 3, 3)
                  for board in plan["boards"])
    for board_number, (board_path, cells, columns, rows) in enumerate(groups):
        if not board_path.is_file():
            raise ValueError(f"Missing painted RGBA board: {board_path}")
        image = Image.open(board_path)
        if image.mode != "RGBA" or image.size != (BOARD_SIZE, BOARD_SIZE):
            raise ValueError(f"Unexpected board format: {board_path}")
        pixels = np.array(image)
        if any(pixels[y, x, 3] > 8 for x, y in
               ((0, 0), (BOARD_SIZE - 1, 0), (0, BOARD_SIZE - 1),
                (BOARD_SIZE - 1, BOARD_SIZE - 1))):
            raise ValueError(f"Board has visible page in a corner: {board_path}")
        sha = digest(board_path)
        for cell in cells:
            frames.append(save_frame(cell, board_path, pixels, columns, rows, sha))
        if board_number % 20 == 0:
            print(f"Exported board {board_number}/{len(groups) - 1}", flush=True)
    frames.extend(transparent_frame(cell) for cell in plan["transparentPlaceholders"])
    frames.sort(key=lambda frame: (frame["group"], frame["direction"], frame["frame"]))
    keys = [(frame["group"], frame["direction"], frame["frame"]) for frame in frames]
    if len(keys) != 1050 or len(set(keys)) != 1050:
        raise ValueError("Incomplete or duplicate frame keys")
    manifest = {
        "assetVersion": "2.0.0-native-board.1", "graphic": GRAPHIC,
        "runtimeGraphic": "0x0273", "animationId": "0x0273",
        "preferredDensity": 4, "frameCount": len(frames),
        "exportMethod": "per-pose native transparent RGBA board; own soft contour; associated-alpha Lanczos once to 4x",
        "fallback2x": "painted-v1 compatibility only; not part of this native 4x production",
        "boardModes": ["native-alpha", "source-transparent-placeholder"],
        "frames": frames,
    }
    path = WORK / GRAPHIC / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n")
    side_frames = [frame for frame in frames
                   if frame["group"] == 0 and frame["direction"] == 2]
    sample_manifest = {
        "graphic": GRAPHIC, "runtimeGraphic": "0x0273",
        "assetVersion": manifest["assetVersion"], "preferredDensity": 4,
        "sampleOnly": True, "frameCount": len(side_frames),
        "sourceManifestSha256": digest(path), "frames": side_frames,
    }
    (WORK / GRAPHIC / "manifest-sample.json").write_text(
        json.dumps(sample_manifest, indent=2) + "\n")
    ratios = np.array([frame["paintedToSourceExtent"] for frame in frames if frame["board"]])
    report = {
        "frameCount": len(frames), "paintedFrameCount": len(ratios),
        "transparentPlaceholderCount": len(frames) - len(ratios),
        "paintedBoardCount": len(groups), "uniqueKeys": len(set(keys)),
        "nativeDensity": DENSITY,
        "nativeAdjustedCount": sum(frame.get("nativeScale", [1, 1]) != [1, 1] for frame in frames),
        "extentRatioPercentiles": {
            "width": np.percentile(ratios[:, 0], [0, 50, 95, 100]).tolist(),
            "height": np.percentile(ratios[:, 1], [0, 50, 95, 100]).tolist(),
        },
        "manifestSha256": digest(path),
    }
    (WORK / "export-qa.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
