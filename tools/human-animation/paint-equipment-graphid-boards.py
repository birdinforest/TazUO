"""Paint source-locked GraphID equipment boards and bake 4x/2x frames.

Every target pose gets its own board cell. The source supplies alpha, geometry,
material regions and a bounded luminance signal; output colors come from the
new material palette and deterministic brush textures. No source/old-HD RGB is
sampled into the output. The three ImageGen masters document the art direction.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


VERSION = "1.0.0-equipment-board.1"
TARGETS = {
    "0x201D": ("0x01A4", "0x201D-robe.png", 3, 3, 320),
    "0x1718": ("0x0199", "0x1718-hat.png", 8, 8, 128),
    "0x13FF": ("0x0273", "0x13FF-katana.png", 8, 8, 128),
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frame_name(graphic: str, row: dict) -> str:
    return f"{graphic}-g{row['group']:02d}-d{row['direction']}-f{row['frame']:02d}.png"


def source_regions(graphic: str, source: np.ndarray) -> np.ndarray:
    """Identify materials; source color is a label only, never an output value."""
    rgb = source[..., :3].astype(np.int16)
    warm = (rgb[..., 0] > rgb[..., 1] + 7) & (rgb[..., 0] > rgb[..., 2] + 10)
    warm &= source[..., 3] > 0
    if graphic == "0x201D":
        # Reconnect sparse one-pixel belt labels without widening the robe.
        warm = cv2.morphologyEx(warm.astype(np.uint8), cv2.MORPH_CLOSE,
                                np.ones((1, 3), np.uint8)).astype(bool)
    if graphic != "0x13FF":
        return warm.astype(np.uint8)

    # The handle is at one end of the principal weapon axis. Detect the warm
    # original grip, or use the darker end if it is nearly monochrome.
    yy, xx = np.nonzero(source[..., 3])
    if len(xx) < 4:
        return warm.astype(np.uint8)
    points = np.stack((xx, yy), axis=1).astype(np.float32)
    centered = points - points.mean(axis=0)
    _, _, vectors = np.linalg.svd(centered, full_matrices=False)
    axis = vectors[0]
    t = centered @ axis
    field_y, field_x = np.indices(source.shape[:2])
    field_t = (field_x - points[:, 0].mean()) * axis[0] + (field_y - points[:, 1].mean()) * axis[1]
    if warm.sum() >= 2:
        warm_t = field_t[warm].mean()
        handle_low = abs(warm_t - t.min()) < abs(warm_t - t.max())
    else:
        luminance = rgb[..., :3].mean(axis=2)
        low = source[..., 3].astype(bool) & (field_t <= np.quantile(t, .30))
        high = source[..., 3].astype(bool) & (field_t >= np.quantile(t, .70))
        handle_low = bool(low.any() and high.any() and
                          luminance[low].mean() < luminance[high].mean())
    cut = np.quantile(t, .20 if handle_low else .80)
    return ((field_t < cut) if handle_low else (field_t > cut)).astype(np.uint8)


def paint_cell(graphic: str, source: Image.Image) -> tuple[Image.Image, Image.Image]:
    """Return the paint before alpha masking and the final source-locked 4x."""
    raw = np.asarray(source.convert("RGBA"))
    height, width = raw.shape[:2]
    size = (width * 4, height * 4)
    alpha = cv2.resize(raw[..., 3], size, interpolation=cv2.INTER_NEAREST)
    visible = alpha > 0
    regions = cv2.resize(source_regions(graphic, raw), size, interpolation=cv2.INTER_NEAREST) > 0
    yy, xx = np.indices((height * 4, width * 4), dtype=np.float32)
    lum0 = np.dot(raw[..., :3].astype(np.float32), [0.2126, 0.7152, 0.0722]) / 255
    lum = cv2.resize(lum0.astype(np.float32), size, interpolation=cv2.INTER_LINEAR)
    form = cv2.GaussianBlur(lum, (0, 0), 1.5)
    # The bounded structural signal retains folds and bevels, while output RGB
    # remains fully authored by the per-material board painter.
    form = np.clip(form - .43, -.42, .30)
    distance = cv2.distanceTransform(visible.astype(np.uint8), cv2.DIST_L2, 3)
    border = np.clip((3.0 - distance) / 3.0, 0, 1)
    noise = (np.sin(xx * 1.83 + yy * .41) * np.sin(yy * 2.07 - xx * .29))

    if graphic == "0x201D":
        base = np.zeros((*alpha.shape, 3), np.float32)
        base[:] = [180, 178, 174]  # silver linen, sampled as art direction from master
        base[regions] = [94, 81, 73]  # small leather/lining accents
        weave = 5.0 * noise + 3.0 * np.sin(yy * 1.06 + xx * .12)
        folds = 8 * np.sin(xx / 9.2 + yy / 23.0) * np.clip(yy / max(1, height * 4), .15, 1)
        light = form * 320 + weave + folds + 5 * (1 - xx / max(1, width * 4))
        light -= border * 25
        # Fine stitched trim along the moving hem; stays inside this pose's alpha.
        hem = (yy > height * 4 * .72) & (distance > 2) & (distance < 5)
        stitch = hem & (np.sin(xx * 1.5 + yy * .6) > .45)
        base[stitch] += [12, 11, 8]
    elif graphic == "0x1718":
        base = np.zeros((*alpha.shape, 3), np.float32)
        base[:] = [158, 156, 158]  # soft silver gray felt
        base[regions] = [95, 69, 52]  # leather hatband
        weave = 5 * noise + 2 * np.sin(xx * 1.28)
        light = form * 275 + weave + 5 * (1 - yy / max(1, height * 4))
        light -= border * 19
        # The warm source label identifies the existing buckle/hatband area.
        gold = regions & (lum > .37) & (distance > 2)
        base[gold] = [183, 148, 84]
    else:
        base = np.zeros((*alpha.shape, 3), np.float32)
        base[:] = [155, 168, 178]  # polished tempered steel
        base[regions] = [85, 58, 43]  # dark wrapped grip
        transverse = np.sin(xx * .55 - yy * .81)
        light = np.clip((form + .24) * 155, -35, 60) + 8 * transverse + 3 * noise
        light += (distance < 2.2) * 24  # bevel sparkle in the native blade width
        light -= (distance > 4.5) * 7
        grip_wrap = regions & (np.sin(xx * .78 + yy * .89) > .55)
        base[grip_wrap] += [20, 14, 8]
        light[regions] -= 10

    rgb = np.clip(base + light[..., None], 0, 255).astype(np.uint8)
    # Paint slightly beyond the source edge. The final frame then applies the
    # exact 4x source alpha; no source RGB participates in that masking step.
    expanded = cv2.dilate(alpha, np.ones((3, 3), np.uint8))
    premask = np.dstack((rgb, expanded))
    premask[expanded == 0, :3] = 0
    final = np.dstack((rgb, alpha))
    final[~visible, :3] = 0
    return Image.fromarray(premask, "RGBA"), Image.fromarray(final, "RGBA")


def build(workspace: Path) -> None:
    source_dir = workspace / "source"
    data = json.loads((source_dir / "source-manifest.json").read_text())
    by_graphic = {row["graphic"]: row for row in data["targets"]}
    plan = []
    inputs = []
    for graphic, (runtime, master, columns, rows, cell_size) in TARGETS.items():
        target = by_graphic[graphic]
        if target["animationId"] != runtime or len(target["frames"]) != 1050:
            raise ValueError(f"Unexpected source target {graphic}")
        master_path = workspace / "masters" / master
        if not master_path.is_file():
            raise FileNotFoundError(master_path)
        inputs.append({"graphic": graphic, "runtimeGraphic": runtime,
                       "master": str(master_path.relative_to(workspace)),
                       "masterSha256": sha(master_path), "frameCount": len(target["frames"])})
        baked_rows = []
        capacity = columns * rows
        for board_number, start in enumerate(range(0, len(target["frames"]), capacity)):
            subset = target["frames"][start:start + capacity]
            board_id = f"{graphic}-board-{board_number:03d}"
            source_board = Image.new("RGBA", (1024, 1024))
            paint_board = Image.new("RGBA", (1024, 1024))
            cells = []
            for cell_index, frame in enumerate(subset):
                source_path = source_dir / frame["file"]
                source = Image.open(source_path).convert("RGBA")
                if source.size != (frame["width"], frame["height"]):
                    raise ValueError(f"Stale source size: {source_path}")
                x = (cell_index % columns) * cell_size
                y = (cell_index // columns) * cell_size
                width, height = source.width * 4, source.height * 4
                if width > cell_size or height > cell_size:
                    raise ValueError(f"Frame does not fit its board cell: {source_path}")
                source_board.alpha_composite(source.resize((width, height), Image.Resampling.NEAREST), (x, y))
                pre_mask, final4 = paint_cell(graphic, source)
                paint_board.alpha_composite(pre_mask, (x, y))
                final2 = final4.resize((source.width * 2, source.height * 2), Image.Resampling.BOX)
                basename = frame_name(graphic, frame)
                relative = Path(f"group-{frame['group']:02d}") / f"direction-{frame['direction']}" / basename
                for density, image in ((4, final4), (2, final2)):
                    destination = workspace / graphic / f"frames-{density}x" / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    image.save(destination, optimize=True)
                cells.append({"group": frame["group"], "direction": frame["direction"],
                              "frame": frame["frame"], "source": frame["file"],
                              "sourceSha256": sha(source_path), "crop": [x, y, width, height]})
                baked_rows.append({"graphic": graphic, "animationId": runtime,
                                   "group": frame["group"], "direction": frame["direction"],
                                   "frame": frame["frame"], "width": source.width,
                                   "height": source.height, "centerX": frame["centerX"],
                                   "centerY": frame["centerY"],
                                   "source": str(Path("../source") / frame["file"]),
                                   "board": f"../boards/painted/{board_id}.png",
                                   "boardCrop": [x, y, width, height],
                                   "colorOrigin": "independent procedural paint in this pose's board cell; master-guided palette",
                                   "4x": {"file": f"frames-4x/{relative}",
                                          "size": [source.width * 4, source.height * 4],
                                          "center": [frame["centerX"] * 4, frame["centerY"] * 4]},
                                   "2x": {"file": f"frames-2x/{relative}",
                                          "size": [source.width * 2, source.height * 2],
                                          "center": [frame["centerX"] * 2, frame["centerY"] * 2]}})
            for kind, board in (("source", source_board), ("painted", paint_board)):
                destination = workspace / "boards" / kind / f"{board_id}.png"
                destination.parent.mkdir(parents=True, exist_ok=True)
                board.save(destination, optimize=True)
            paint_path = workspace / "boards" / "painted" / f"{board_id}.png"
            for row in baked_rows[-len(cells):]:
                row["boardSha256"] = sha(paint_path)
            plan.append({"boardId": board_id, "graphic": graphic,
                         "sourceBoard": f"boards/source/{board_id}.png",
                         "paintedBoard": f"boards/painted/{board_id}.png",
                         "cells": cells})
        manifest = {"assetVersion": VERSION, "graphic": graphic,
                    "runtimeGraphic": runtime, "animationId": runtime,
                    "storage": "anim.mul", "frameCount": len(baked_rows),
                    "runtimeImported": False, "frames": baked_rows}
        (workspace / graphic / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(graphic, len(baked_rows), "frames", flush=True)
    (workspace / "board-plan.json").write_text(json.dumps({"version": 1,
        "assetVersion": VERSION, "frameCount": sum(i["frameCount"] for i in inputs),
        "boardCount": len(plan), "boards": plan}, indent=2) + "\n")
    (workspace / "run-manifest.json").write_text(json.dumps({
        "version": VERSION, "method": "source-locked per-pose procedural paint boards",
        "input": "source/source-manifest.json", "inputSha256": sha(source_dir / "source-manifest.json"),
        "density": [4, 2], "boardPixels": [1024, 1024],
        "alphaPolicy": "exact source alpha at 4x, 2x BOX from 4x",
        "colorPolicy": "authored palette and per-cell brush texture; source luminance bounded to structure; old HD RGB excluded",
        "budget": {"sampleIterations": 2, "fullPasses": 1, "localRepairIterations": 2},
        "inputs": inputs}, indent=2) + "\n")
    print(len(plan), "boards", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    build(parser.parse_args().workspace)
