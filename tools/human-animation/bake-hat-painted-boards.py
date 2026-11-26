"""Bake 0x1718 frames from actual per-pose painted boards, never source RGB."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


GRAPHIC = "0x1718"
VERSION = "2.0.1-painted-board-edge-motion.1"
TWO_X_PREFILTER_SIGMA = 0.8


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def nearest_colors(rgb: np.ndarray, donors: np.ndarray) -> np.ndarray:
    if not donors.any():
        raise ValueError("Painted cell has no material pixels")
    _, labels = cv2.distanceTransformWithLabels(
        (~donors).astype(np.uint8), cv2.DIST_L2, 5,
        labelType=cv2.DIST_LABEL_PIXEL)
    lookup = np.zeros((int(labels.max()) + 1, 3), np.uint8)
    lookup[labels[donors]] = rgb[donors]
    return lookup[labels]


def frame_name(cell: dict) -> str:
    return f"{GRAPHIC}-g{cell['group']:02d}-d{cell['direction']}-f{cell['frame']:02d}.png"


def tone_correct(image: Image.Image, gain: float) -> Image.Image:
    pixels = np.asarray(image).copy()
    pixels[..., :3] = np.clip(pixels[..., :3].astype(np.float32) * gain, 0, 255).astype(np.uint8)
    return Image.fromarray(pixels, "RGBA")


def downsample_2x(image4: Image.Image) -> Image.Image:
    """Low-pass same-frame 4x paint before sampling the 2x runtime density."""
    pixels = np.asarray(image4.convert("RGBA"))
    height, width = pixels.shape[:2]
    visible = pixels[..., 3] > 0
    extended = nearest_colors(pixels[..., :3], visible)
    filtered = cv2.GaussianBlur(extended, (0, 0), TWO_X_PREFILTER_SIGMA)
    size = (width // 2, height // 2)
    rgb2 = cv2.resize(filtered, size, interpolation=cv2.INTER_AREA)
    alpha2 = cv2.resize(pixels[..., 3], size, interpolation=cv2.INTER_AREA)
    result = np.dstack((rgb2, alpha2))
    result[alpha2 == 0, :3] = 0
    return Image.fromarray(result, "RGBA")


def bake_cell(board: np.ndarray, cell: dict, source: Image.Image):
    x, y, width, height = cell["crop"]
    painted = board[y:y+height, x:x+width].copy()
    if painted.shape != (source.height * 9, source.width * 9, 4):
        raise ValueError(f"Wrong board crop {cell}")
    raw = np.asarray(source.convert("RGBA"))
    alpha9 = cv2.resize(raw[..., 3], (width, height), interpolation=cv2.INTER_NEAREST)
    rgb = painted[..., :3].copy()
    pa = painted[..., 3]
    valid = (pa > 96) & (rgb[..., 0] > 30) & (rgb[..., 1] > 25) & \
            (rgb[..., 2].astype(np.int16) < rgb[..., 0].astype(np.int16) + 55)
    visible = alpha9 > 0
    if not valid.any() or not visible.any():
        raise ValueError(f"Missing hat paint in cell {cell}")
    coverage = float(valid[visible].mean())
    if coverage < .55:
        raise ValueError(f"Low direct paint coverage {coverage:.3f} in {cell}")

    # A small amount of generated paint may miss the source silhouette. Use
    # ONLY nearby pixels from this same painted cell and material to fill it.
    source_warm = (raw[..., 0].astype(np.int16) > raw[..., 1].astype(np.int16) + 7) & \
                  (raw[..., 0].astype(np.int16) > raw[..., 2].astype(np.int16) + 10)
    warm = cv2.resize(source_warm.astype(np.uint8), (width, height),
                      interpolation=cv2.INTER_NEAREST).astype(bool)
    painted_warm = (rgb[..., 0].astype(np.int16) > rgb[..., 1].astype(np.int16) + 12) & \
                   (rgb[..., 0].astype(np.int16) > rgb[..., 2].astype(np.int16) + 20)
    donor_warm = valid & painted_warm
    donor_cloth = valid & ~painted_warm
    if not donor_warm.any():
        donor_warm = valid
    if not donor_cloth.any():
        donor_cloth = valid
    warm_fill = nearest_colors(rgb, donor_warm)
    cloth_fill = nearest_colors(rgb, donor_cloth)
    missing = ~valid
    rgb[missing & warm] = warm_fill[missing & warm]
    rgb[missing & ~warm] = cloth_fill[missing & ~warm]

    # Use source luminance only as a bounded interior structure cue. The old
    # .08 minimum painted an unstable black rim wherever the original one-pixel
    # outline touched the silhouette. Fade the cue out over that outer pixel.
    luminance = np.dot(raw[..., :3].astype(np.float32),
                       [0.2126, 0.7152, 0.0722]) / 255.0
    luminance9 = cv2.resize(luminance.astype(np.float32), (width, height),
                            interpolation=cv2.INTER_LINEAR)
    distance = cv2.distanceTransform(visible.astype(np.uint8), cv2.DIST_L2, 3)
    interior = np.clip((distance - 1) / 8, 0, 1)
    bounded = .72 + .28 * np.clip((luminance9 - .03) / .22, 0, 1)
    structure = 1 - interior * (1 - bounded)
    # Tiny detached source components are shadow/impact marks rather than the
    # hat's silhouette. Keep those dark without restoring the full black rim.
    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        (raw[..., 3] > 0).astype(np.uint8), 8)
    if count > 1:
        small = (labels > 0) & (stats[labels, cv2.CC_STAT_AREA] <= 2)
        small9 = cv2.resize(small.astype(np.uint8), (width, height),
                            interpolation=cv2.INTER_NEAREST).astype(bool)
        structure[small9] = np.minimum(structure[small9], .25)
    rgb = np.clip(rgb.astype(np.float32) * structure[..., None], 0, 255).astype(np.uint8)

    # RGB is now complete before applying source alpha. Preserve the raw
    # generator crop separately for visual pre-mask inspection.
    pre_mask = Image.fromarray(np.dstack((rgb, pa)), "RGBA").resize(
        (source.width * 4, source.height * 4), Image.Resampling.LANCZOS)
    color4 = Image.fromarray(rgb, "RGB").resize(
        (source.width * 4, source.height * 4), Image.Resampling.LANCZOS)
    alpha4 = source.getchannel("A").resize(color4.size, Image.Resampling.NEAREST)
    final_array = np.asarray(Image.merge("RGBA", (*color4.split(), alpha4))).copy()
    final_array[final_array[..., 3] == 0, :3] = 0
    final4 = Image.fromarray(final_array, "RGBA")
    final2 = downsample_2x(final4)
    return pre_mask, final4, final2, coverage, float((missing & visible).mean())


def build(root: Path, partial: bool):
    plan = json.loads((root / "board-plan.json").read_text())
    if plan["method"] != "画格动画帧" or plan["graphic"] != GRAPHIC or plan["frameCount"] != 1050:
        raise ValueError("Wrong painted-board plan")
    source_dir = root / "source"
    source_manifest = json.loads((source_dir / "source-manifest.json").read_text())
    target, = [t for t in source_manifest["targets"] if t["graphic"] == GRAPHIC]
    source_keys = {(f["group"], f["direction"], f["frame"]) for f in target["frames"]}
    frames = []
    for board_record in plan["boards"]:
        path = root / board_record["paintedBoard"]
        if not path.exists():
            if partial:
                continue
            raise FileNotFoundError(path)
        if sha(root / board_record["sourceBoard"]) != board_record["sourceBoardSha256"]:
            raise ValueError(f"Source board changed: {board_record['boardId']}")
        with Image.open(path) as image:
            if image.mode != "RGBA":
                raise ValueError(f"Painted board is not RGBA: {path}")
            board = np.asarray(image.resize((1024, 1024), Image.Resampling.LANCZOS))
        board_sha = sha(path)
        # One bounded exposure gain per board suppresses color jumps at board
        # boundaries without changing texture or introducing another RGB source.
        tone_samples = []
        for cell in board_record["cells"]:
            with Image.open(source_dir / cell["sourceFile"]) as image:
                pose = image.convert("RGBA")
            _, sample4, _, _, _ = bake_cell(board, cell, pose)
            src_pixels = np.asarray(pose)
            painted_pixels = np.asarray(sample4)
            source_mask = src_pixels[..., 3] > 127
            painted_mask = painted_pixels[..., 3] > 127
            source_gray = float(np.dot(src_pixels[source_mask, :3].mean(axis=0),
                                       [0.2126, 0.7152, 0.0722]))
            painted_gray = float(np.dot(painted_pixels[painted_mask, :3].mean(axis=0),
                                        [0.2126, 0.7152, 0.0722]))
            tone_samples.append((source_gray, painted_gray))
        expected = .7 * np.mean([pair[0] for pair in tone_samples]) + .3 * 120
        observed = np.mean([pair[1] for pair in tone_samples])
        board_tone_gain = float(np.clip(expected / observed, .78, 1.22))
        for cell in board_record["cells"]:
            source_path = source_dir / cell["sourceFile"]
            if sha(source_path) != cell["sourceSha256"]:
                raise ValueError(f"Source pose changed: {source_path}")
            with Image.open(source_path) as image:
                source = image.convert("RGBA")
            if source.size != (cell["width"], cell["height"]):
                raise ValueError(f"Source crop changed: {source_path}")
            pre, hd4, hd2, coverage, fill_ratio = bake_cell(board, cell, source)
            pre = tone_correct(pre, board_tone_gain)
            hd4 = tone_correct(hd4, board_tone_gain)
            hd2 = downsample_2x(hd4)
            name = frame_name(cell)
            relative = Path(f"group-{cell['group']:02d}") / f"direction-{cell['direction']}" / name
            for density, image in ((4, hd4), (2, hd2)):
                dest = root / GRAPHIC / f"frames-{density}x" / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                image.save(dest, optimize=True)
            pre_path = root / GRAPHIC / "stages" / "pre-mask-4x" / relative
            pre_path.parent.mkdir(parents=True, exist_ok=True)
            pre.save(pre_path, optimize=True)
            frames.append({"graphic": GRAPHIC, "animationId": target["animationId"],
                "group": cell["group"], "direction": cell["direction"], "frame": cell["frame"],
                "source": f"../source/{cell['sourceFile']}", "sourceSha256": cell["sourceSha256"],
                "width": source.width, "height": source.height,
                "centerX": cell["centerX"], "centerY": cell["centerY"],
                "board": f"../{board_record['paintedBoard']}", "boardSha256": board_sha,
                "boardCrop": cell["crop"], "directBoardCoverage": coverage,
                "sameCellFillRatio": fill_ratio, "boardToneGain": board_tone_gain,
                "2xPrefilterSigma": TWO_X_PREFILTER_SIGMA,
                "preMask4x": f"stages/pre-mask-4x/{relative}",
                "colorOrigin": "current pose's ImageGen painted board cell",
                "4x": {"file": f"frames-4x/{relative}",
                       "size": [source.width * 4, source.height * 4],
                       "center": [cell["centerX"] * 4, cell["centerY"] * 4]},
                "2x": {"file": f"frames-2x/{relative}",
                       "size": [source.width * 2, source.height * 2],
                       "center": [cell["centerX"] * 2, cell["centerY"] * 2]}})
    keys = {(f["group"], f["direction"], f["frame"]) for f in frames}
    if len(keys) != len(frames) or not keys <= source_keys:
        raise ValueError("Duplicate or unknown frame keys")
    if not partial and keys != source_keys:
        raise ValueError("Incomplete hat animation")
    manifest = {"assetVersion": VERSION, "graphic": GRAPHIC,
                "runtimeGraphic": "0x0199", "animationId": "0x0199",
                "storage": "anim.mul", "frameCount": len(frames),
                "runtimeImported": False, "frames": frames}
    output = root / GRAPHIC / "manifest.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Baked {len(frames)} painted hat frames; min direct coverage {min(f['directBoardCoverage'] for f in frames):.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--partial", action="store_true", help="Bake available boards for sample review only")
    args = parser.parse_args()
    build(args.workspace, args.partial)
