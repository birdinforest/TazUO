"""Export 0x201D native painted boards with one alpha-aware Lanczos step."""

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
WORK = ROOT / "art/human-animation/equipment-0x201D-native-4x-v2"
SOURCE = ROOT / "art/human-animation/equipment-0x201D-0x1718-0x13FF-v1/source"
OLD = ROOT / "art/human-animation/equipment-0x201D-painted-v1"
GRAPHIC = "0x201D"
REVIEWED_EXPANDED_CONTOUR_BOARDS = {11, 82, 87, 88, 91, 94, 97, 98}
# The first frame on board 011 was painted lower than the guide. Register its
# complete native silhouette to the neighboring loop frames without changing
# its painted pixels or using the source alpha as a final mask.
ANCHOR_CORRECTIONS_4X = {(2, 0, 9): (-6, 12)}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rnd(value: float) -> int:
    return math.floor(value + 0.5)


def clean_cell(slot: np.ndarray) -> tuple[Image.Image, tuple[int, int, int, int], int]:
    alpha = slot[:, :, 3]
    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        (alpha > 8).astype(np.uint8), 8
    )
    if count < 2:
        raise ValueError("Empty painted cell")
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    area = int(stats[largest, cv2.CC_STAT_AREA])
    if area < 8_000:
        raise ValueError(f"Painted component too small: {area}")
    # Some actions intentionally show a separate trailing cloth panel. Keep
    # every substantial part drawn in this cell; only tiny detached noise is
    # removed. The source silhouette never becomes the output mask.
    substantial = [i for i in range(1, count)
                   if stats[i, cv2.CC_STAT_AREA] >= max(150, area * 0.01)]
    keep = cv2.dilate(np.isin(labels, substantial).astype(np.uint8),
                      np.ones((5, 5), np.uint8)) > 0
    pixels = slot.copy()
    pixels[:, :, 3][~keep] = 0
    pixels[:, :, :3][pixels[:, :, 3] == 0] = 0
    visible = np.argwhere(pixels[:, :, 3] > 0)
    left = max(0, int(visible[:, 1].min()) - 3)
    top = max(0, int(visible[:, 0].min()) - 3)
    right = min(slot.shape[1], int(visible[:, 1].max()) + 4)
    bottom = min(slot.shape[0], int(visible[:, 0].max()) + 4)
    if min(left, top, slot.shape[1] - right, slot.shape[0] - bottom) < 3:
        raise ValueError("Painted silhouette touches the cell border")
    return Image.fromarray(pixels[top:bottom, left:right], "RGBA"), \
        (left, top, right, bottom), area


def alpha_lanczos(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    image = image.convert("RGBa").resize(size, Image.Resampling.LANCZOS).convert("RGBA")
    pixels = np.array(image)
    pixels[:, :, :3][pixels[:, :, 3] == 0] = 0
    return Image.fromarray(pixels, "RGBA")


def source_iou(painted: Image.Image, size4: tuple[int, int],
               center4: tuple[int, int], source: Path, cell: dict) -> float:
    """Measure silhouette registration on a shared 4x logical canvas."""
    reference = Image.open(source).convert("RGBA")
    original_alpha = reference.getchannel("A").resize(
        (reference.width * 4, reference.height * 4), Image.Resampling.NEAREST)
    painted_alpha = painted.getchannel("A").resize(size4, Image.Resampling.LANCZOS)
    side = 512
    a = np.zeros((side, side), np.uint8)
    b = np.zeros_like(a)
    placements = [
        (a, original_alpha, 256 - cell["centerX"] * 4,
         350 - (cell["height"] + cell["centerY"]) * 4),
        (b, painted_alpha, 256 - center4[0],
         350 - size4[1] - center4[1]),
    ]
    for canvas, alpha, x, y in placements:
        arr = np.array(alpha)
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(side, x + arr.shape[1]), min(side, y + arr.shape[0])
        if x0 < x1 and y0 < y1:
            canvas[y0:y1, x0:x1] = arr[y0 - y:y1 - y, x0 - x:x1 - x]
    aa, bb = a > 128, b > 128
    return float(np.count_nonzero(aa & bb) / max(1, np.count_nonzero(aa | bb)))


def save_frame(cell: dict, native: Image.Image, native_left: int,
               native_top: int, density: float, anchor: tuple[float, float],
               board_path: Path, area: int) -> dict:
    key = cell["group"], cell["direction"], cell["frame"]
    if digest(SOURCE / cell["sourceFile"]) != cell["sourceSha256"]:
        raise ValueError(f"Source changed: {key}")
    size4 = (rnd(native.width * 4 / density), rnd(native.height * 4 / density))
    center4 = (rnd((anchor[0] - native_left) * 4 / density),
               rnd((anchor[1] - native_top) * 4 / density - size4[1]))
    correction = ANCHOR_CORRECTIONS_4X.get(key, (0, 0))
    center4 = (center4[0] + correction[0], center4[1] + correction[1])
    name = f"{GRAPHIC}-g{key[0]:02d}-d{key[1]}-f{key[2]:02d}.png"
    folder = f"group-{key[0]:02d}/direction-{key[1]}"
    native_path = WORK / "stages/native" / folder / name
    four_path = WORK / GRAPHIC / "frames-4x" / folder / name
    for path in (native_path, four_path):
        path.parent.mkdir(parents=True, exist_ok=True)
    native.save(native_path, optimize=True)
    alpha_lanczos(native, size4).save(four_path, optimize=True)
    overlap = source_iou(native, size4, center4, SOURCE / cell["sourceFile"], cell)
    return {
        "graphic": GRAPHIC, "group": key[0], "direction": key[1], "frame": key[2],
        "width": cell["width"], "height": cell["height"],
        "centerX": cell["centerX"], "centerY": cell["centerY"],
        "source": cell["sourceFile"], "sourceSha256": cell["sourceSha256"],
        "board": str(board_path.relative_to(WORK)), "boardSha256": digest(board_path),
        "nativeDensity": density,
        "nativeCrop": [native_left, native_top, native.width, native.height],
        "nativeFile": str(native_path.relative_to(WORK)),
        "nativeSha256": digest(native_path), "paintedArea": area,
        "sourceSilhouetteIoU": overlap,
        "anchorCorrection4x": list(correction),
        "4x": {"file": str(four_path.relative_to(WORK / GRAPHIC)),
               "size": list(size4), "center": list(center4),
               "sha256": digest(four_path)},
    }


def main() -> None:
    plan = json.loads((WORK / "board-plan.json").read_text())
    rows = []
    failures = []
    pose_diagnostics = []
    for board_entry in plan["boards"]:
        board_path = WORK / board_entry["painted"]
        if not board_path.exists():
            failures.append({"board": board_entry["boardId"], "error": "Not painted"})
            continue
        board = Image.open(board_path)
        if board.mode != "RGBA" or board.width != board.height or any(
            board.getpixel(point)[3] > 2 for point in
            [(0, 0), (board.width - 1, 0), (0, board.height - 1),
             (board.width - 1, board.height - 1)]
        ):
            failures.append({"board": board_entry["boardId"],
                             "error": "Board is not transparent RGBA"})
            continue
        scale = board.width / plan["canvas"][0]
        density = plan["guideDensity"] * scale
        if density <= 4:
            failures.append({"board": board_entry["boardId"],
                             "error": "Native density is not above 4x"})
            continue
        pixels = np.array(board)
        # ImageGen sometimes gives empty canvas pixels alpha 1. Removing that
        # invisible page noise is a native-size board adjustment, not a mask
        # borrowed from the original sprite.
        pixels[:, :, 3][pixels[:, :, 3] <= 2] = 0
        pixels[:, :, :3][pixels[:, :, 3] == 0] = 0
        adjusted_path = WORK / "boards/adjusted" / board_path.name
        adjusted_path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(pixels, "RGBA").save(adjusted_path, optimize=True)
        for cell in board_entry["cells"]:
            col, row = cell["cellIndex"] % 3, cell["cellIndex"] // 3
            x0 = rnd(col * board.width / 3)
            x1 = rnd((col + 1) * board.width / 3)
            y0 = rnd(row * board.height / 3)
            y1 = rnd((row + 1) * board.height / 3)
            try:
                native, crop, area = clean_cell(pixels[y0:y1, x0:x1])
                left, top = x0 + crop[0], y0 + crop[1]
                anchor = tuple(v * scale for v in cell["guideAnchor"])
                frame = save_frame(cell, native, left, top, density,
                                   anchor, adjusted_path, area)
                frame["rawBoard"] = str(board_path.relative_to(WORK))
                frame["rawBoardSha256"] = digest(board_path)
                rows.append(frame)
                if frame["sourceSilhouetteIoU"] < 0.78:
                    diagnostic = {"board": board_entry["boardId"],
                                  "frame": cell["cellIndex"],
                                  "sourceSilhouetteIoU": frame["sourceSilhouetteIoU"],
                                  "review": f"review/board-{board_entry['boardId'][-3:]}-source-painted.jpg"}
                    pose_diagnostics.append(diagnostic)
                    if int(board_entry["boardId"][-3:]) not in REVIEWED_EXPANDED_CONTOUR_BOARDS:
                        failures.append({"board": board_entry["boardId"],
                                         "frame": cell["cellIndex"],
                                         "error": "Low silhouette overlap needs visual review",
                                         "iou": frame["sourceSilhouetteIoU"]})
            except (ValueError, OSError) as exc:
                failures.append({"board": board_entry["boardId"],
                                 "frame": cell["cellIndex"], "error": str(exc)})
    sample = json.loads((WORK / GRAPHIC / "manifest-sample.json").read_text())
    for item in sample["frames"]:
        key = item["group"], item["direction"], item["frame"]
        rows.append({
            "graphic": GRAPHIC, "group": key[0], "direction": key[1], "frame": key[2],
            "width": item["sourceSize"][0], "height": item["sourceSize"][1],
            "centerX": item["sourceCenter"][0], "centerY": item["sourceCenter"][1],
            "source": item["source"], "sourceSha256": item["sourceSha256"],
            "board": item["board"], "boardSha256": item["boardSha256"],
            "nativeDensity": item["nativeDensity"], "nativeCrop": item["nativeCrop"],
            "nativeFile": item["nativeFile"], "nativeSha256": item["nativeSha256"],
            "sourceSilhouetteIoU": source_iou(
                Image.open(WORK / item["nativeFile"]), tuple(item["4x"]["size"]),
                tuple(item["4x"]["center"]), SOURCE / item["source"],
                {"centerX": item["sourceCenter"][0],
                 "centerY": item["sourceCenter"][1],
                 "height": item["sourceSize"][1]}),
            "4x": item["4x"],
        })
    baseline = json.loads((OLD / GRAPHIC / "manifest.json").read_text())
    old_by_key = {(f["group"], f["direction"], f["frame"]): f
                  for f in baseline["frames"]}
    for item in rows:
        key = item["group"], item["direction"], item["frame"]
        old = old_by_key[key]
        old_path = OLD / GRAPHIC / old["2x"]["file"]
        two_path = WORK / GRAPHIC / old["2x"]["file"]
        two_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(old_path, two_path)
        item["2x"] = old["2x"]
    rows.sort(key=lambda f: (f["group"], f["direction"], f["frame"]))
    if len(rows) != len({(f["group"], f["direction"], f["frame"]) for f in rows}):
        failures.append({"error": "Duplicate frame keys"})
    report = {"expected": 1050, "exported": len(rows),
              "passed": len(rows) == 1050 and not failures,
              "minSourceSilhouetteIoU": min((f["sourceSilhouetteIoU"] for f in rows),
                                             default=None),
              "poseDiagnostics": pose_diagnostics,
              "manualReviewedExpandedContourBoards": [
                  f"0x201D-board-{n:03d}" for n in sorted(REVIEWED_EXPANDED_CONTOUR_BOARDS)
              ],
              "failures": failures}
    (WORK / "review/qa-report.json").write_text(json.dumps(report, indent=2) + "\n")
    if report["passed"]:
        manifest = {
            "assetVersion": "2.0.0-native-board-lanczos-4x.1",
            "graphic": GRAPHIC, "runtimeGraphic": "0x01A4",
            "animationId": "0x01A4", "preferredDensity": 4,
            "frameCount": len(rows),
            "method": "Native per-pose RGBA; own contour; one associated-alpha Lanczos to 4x",
            "fallback2x": "painted-v1 2x compatibility frames, not new native-board output",
            "frames": rows,
        }
        (WORK / GRAPHIC / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "failures"}))
    if failures:
        print(f"{len(failures)} failures; see review/qa-report.json")


if __name__ == "__main__":
    main()
