"""Bake 0x201D frames from painted boards. Paint supplies RGB and the silhouette."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


VERSION = "1.1.2-fringe-color.1"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def soft_alpha(rgb: np.ndarray) -> np.ndarray:
    """Separate painted cloth from a white page. Same curve as the static soft mask."""
    channels = rgb.astype(np.float32)
    darkness = 255.0 - channels.min(axis=2)
    chroma = channels.max(axis=2) - channels.min(axis=2)
    from_color = np.clip((chroma - 8.0) / 12.0, 0.0, 1.0)
    from_shade = np.clip((darkness - 6.0) / 22.0, 0.0, 1.0)
    return np.maximum(from_color, from_shade)


def borrow_opaque_color(painted: np.ndarray, opaque: np.ndarray) -> np.ndarray:
    """Color of the nearest opaque pixel.

    ``DIST_LABEL_PIXEL`` labels identify zero pixels. They are not linear coordinates.
    """
    src = np.where(opaque, 0, 255).astype(np.uint8)
    _, labels = cv2.distanceTransformWithLabels(src, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(opaque)
    labs = labels[ys, xs]
    lut_y = np.full(int(labels.max()) + 1, -1, np.int32)
    lut_x = np.full(int(labels.max()) + 1, -1, np.int32)
    lut_y[labs] = ys
    lut_x[labs] = xs
    return painted[lut_y[labels], lut_x[labels]]


def painted_rgba(painted: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Keep the painted silhouette. Replace only the white page fringe.

    Coverage is the cell's own soft mask, so the outline stays at the painted
    resolution. The original sprite's alpha is coarser and cuts that outline
    into 4×4 steps. Page white, and a pale rim that is lighter than the cloth
    inside it, takes its color from that interior cloth.
    """
    soft = soft_alpha(painted)
    trusted = soft >= 0.98
    color = painted.astype(np.float32).copy()
    core = trusted
    if trusted.any():
        distance = cv2.distanceTransform(trusted.astype(np.uint8), cv2.DIST_L2, 3)
        inner = trusted & (distance >= 3.0)
        if inner.any():
            core = inner
            borrowed = borrow_opaque_color(painted, core).astype(np.float32)
            pale_rim = trusted & (distance < 3.0) & (color.mean(axis=2) > borrowed.mean(axis=2) + 25.0)
            replace = (~trusted) | pale_rim
            color[replace] = borrowed[replace]
    alpha = np.clip(np.rint(soft * 255.0), 0, 255).astype(np.uint8)
    alpha[core] = 255
    color[core] = painted[core]
    return color, alpha, core


def frame_name(graphic: str, cell: dict) -> str:
    return f"{graphic}-g{cell['group']:02d}-d{cell['direction']}-f{cell['frame']:02d}.png"


def downsample_2x(image4: Image.Image) -> Image.Image:
    """Premultiply, sample with Lanczos, then restore straight RGBA."""
    pixels = np.asarray(image4.convert("RGBA")).astype(np.float32)
    alpha = pixels[..., 3:4] / 255.0
    premul = pixels[..., :3] * alpha
    size = (image4.width // 2, image4.height // 2)
    premul2 = cv2.resize(premul, size, interpolation=cv2.INTER_LANCZOS4)
    alpha2 = cv2.resize(alpha[..., 0], size, interpolation=cv2.INTER_LANCZOS4)
    rgb2 = np.zeros_like(premul2)
    visible = alpha2 > 1.0 / 255.0
    rgb2[visible] = premul2[visible] / alpha2[visible, None]
    output = np.zeros((size[1], size[0], 4), np.uint8)
    output[..., :3] = np.clip(np.rint(rgb2), 0, 255).astype(np.uint8)
    output[..., 3] = np.clip(np.rint(alpha2 * 255.0), 0, 255).astype(np.uint8)
    output[output[..., 3] == 0, :3] = 0
    return Image.fromarray(output, "RGBA")


def bake_cell(board: np.ndarray, cell: dict, source: Image.Image):
    x, y, width, height = cell["crop"]
    painted = board[y:y + height, x:x + width, :3].copy()
    if painted.shape[:2] != (height, width):
        raise ValueError(f"Wrong board crop {cell}")
    raw = np.asarray(source.convert("RGBA"))
    if (raw.shape[1] * 4, raw.shape[0] * 4) != (width, height):
        raise ValueError(f"Source size does not match the 4× cell {cell}")
    color, alpha8, core = painted_rgba(painted)
    visible = raw[..., 3] > 0
    if not visible.any():
        # Some equipment frames are stored blank. They stay transparent and
        # do not borrow paint from a neighboring pose.
        empty = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        return empty, empty, downsample_2x(empty), 0.0, 0.0
    if not core.any():
        raise ValueError(f"Missing robe paint in cell {cell}")
    source_visible = cv2.resize(raw[..., 3], (width, height), interpolation=cv2.INTER_NEAREST) > 0
    soft = soft_alpha(painted)
    coverage = float((soft[source_visible] >= 0.5).mean())

    luminance = np.dot(raw[..., :3].astype(np.float32), [0.2126, 0.7152, 0.0722]) / 255.0
    luminance4 = cv2.resize(luminance, (width, height), interpolation=cv2.INTER_LINEAR)
    distance = cv2.distanceTransform(core.astype(np.uint8), cv2.DIST_L2, 3)
    fade = np.clip((distance - 1.0) / 8.0, 0.0, 1.0)
    bounded = 0.88 + 0.12 * np.clip((luminance4 - 0.05) / 0.35, 0.0, 1.0)
    structure = 1.0 - fade * (1.0 - bounded)
    shaded = color.copy()
    shaded[core] *= structure[core, None]
    final = np.zeros((height, width, 4), np.uint8)
    final[..., :3] = np.clip(np.rint(shaded), 0, 255).astype(np.uint8)
    final[..., 3] = alpha8
    final[alpha8 == 0, :3] = 0
    final4 = Image.fromarray(final, "RGBA")
    return final4, final4, downsample_2x(final4), coverage, 0.0


def load_board(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
        if rgba.size != (1024, 1024):
            rgba = rgba.resize((1024, 1024), Image.Resampling.LANCZOS)
        return np.asarray(rgba)


def build(workspace: Path, partial: bool) -> None:
    plan = json.loads((workspace / "board-plan.json").read_text())
    graphic = plan["graphic"]
    if plan["method"] != "画格动画帧" or not isinstance(graphic, str):
        raise ValueError("Wrong painted-board plan")
    source_root = Path(plan["sourceRoot"])
    frames = []
    for board_record in plan["boards"]:
        painted_path = workspace / board_record["paintedBoard"]
        if not painted_path.exists():
            alternate = painted_path.with_suffix(".jpg")
            painted_path = alternate if alternate.exists() else painted_path
        if not painted_path.exists():
            if partial:
                continue
            raise FileNotFoundError(workspace / board_record["paintedBoard"])
        if sha(workspace / board_record["sourceBoard"]) != board_record["sourceBoardSha256"]:
            raise ValueError(f"Source board changed: {board_record['boardId']}")
        board = load_board(painted_path)
        board_sha = sha(painted_path)
        for cell in board_record["cells"]:
            source_path = source_root / cell["sourceFile"]
            if sha(source_path) != cell["sourceSha256"]:
                raise ValueError(f"Source pose changed: {source_path}")
            with Image.open(source_path) as image:
                source = image.convert("RGBA")
            pre, hd4, hd2, coverage, fill_ratio = bake_cell(board, cell, source)
            name = frame_name(graphic, cell)
            relative = Path(f"group-{cell['group']:02d}") / f"direction-{cell['direction']}" / name
            for density, baked in ((4, hd4), (2, hd2)):
                dest = workspace / graphic / f"frames-{density}x" / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                baked.save(dest)
            pre_path = workspace / graphic / "stages" / "pre-mask-4x" / relative
            pre_path.parent.mkdir(parents=True, exist_ok=True)
            pre.save(pre_path)
            frames.append({
                "graphic": graphic,
                "animationId": plan["animationId"],
                "group": cell["group"],
                "direction": cell["direction"],
                "frame": cell["frame"],
                "source": cell["sourceFile"],
                "sourceSha256": cell["sourceSha256"],
                "width": source.width,
                "height": source.height,
                "centerX": cell["centerX"],
                "centerY": cell["centerY"],
                "board": board_record["boardId"],
                "boardFile": painted_path.relative_to(workspace).as_posix(),
                "boardSha256": board_sha,
                "boardCrop": cell["crop"],
                "directBoardCoverage": coverage,
                "sameCellFillRatio": fill_ratio,
                "structure": "source luminance ×0.12 inside the painted cloth; the silhouette is the painted soft mask; page white takes its color from interior cloth",
                "colorOrigin": "current pose's painted board cell",
                "preMask4x": f"stages/pre-mask-4x/{relative.as_posix()}",
                "4x": {
                    "file": f"frames-4x/{relative.as_posix()}",
                    "size": [source.width * 4, source.height * 4],
                    "center": [cell["centerX"] * 4, cell["centerY"] * 4],
                },
                "2x": {
                    "file": f"frames-2x/{relative.as_posix()}",
                    "size": [source.width * 2, source.height * 2],
                    "center": [cell["centerX"] * 2, cell["centerY"] * 2],
                },
            })
    keys = {(item["group"], item["direction"], item["frame"]) for item in frames}
    if len(keys) != len(frames):
        raise ValueError("Duplicate frame keys")
    if not partial and len(frames) != plan["frameCount"]:
        raise ValueError(f"Incomplete animation: {len(frames)} of {plan['frameCount']}")
    manifest = {
        "assetVersion": VERSION,
        "graphic": graphic,
        "runtimeGraphic": plan["runtimeGraphic"],
        "animationId": plan["animationId"],
        "method": "画格动画帧",
        "frameCount": len(frames),
        "frames": frames,
    }
    output = workspace / graphic / "manifest.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + "\n")
    if frames:
        low = min(item["directBoardCoverage"] for item in frames)
        print(f"Baked {len(frames)} frames; min direct coverage {low:.3f}")
    else:
        print("No painted boards to bake")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--partial", action="store_true")
    args = parser.parse_args()
    build(args.workspace, args.partial)
