"""Bake all 0x003D/0x0249 actions from per-pose boards into an offline review pack."""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
from importlib import import_module
import json
import os
from pathlib import Path
import struct

import numpy as np
from PIL import Image


source_tools = import_module("export-player-source")
side = import_module("bake-dragon-side-motion")
viewer = import_module("make-dragon-full-review")
full = import_module("bake-dragon-full-review")
mounted = import_module("bake-mounted-dragon-review")
GRAPHICS = ("0x003D", "0x0249")
VERSION = "7.0.1-board-all-actions-thigh-repair.1"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def key(frame: dict) -> tuple[int, int, int]:
    return frame["group"], frame["direction"], frame["frame"]


def filename(graphic: str, frame: dict) -> str:
    group, direction, number = key(frame)
    return f"{graphic}-g{group:02d}-d{direction}-f{number:02d}.png"


def source_targets(workspace: Path):
    content = json.loads((workspace / "source/source-manifest.json").read_text())
    return {target["graphic"]: target for target in content["targets"]
            if target["graphic"] in GRAPHICS}


def validate_mul(data_dir: Path, target: dict, source_dir: Path):
    """Reject a stale export or mapping before painting it into client geometry."""
    by_slot = defaultdict(list)
    for frame in target["frames"]:
        by_slot[frame["group"], frame["direction"]].append(frame)
    filebase = target["source"]
    index = (data_dir / f"{filebase}.idx").read_bytes()
    with (data_dir / f"{filebase}.mul").open("rb") as stream:
        for (group, direction), rows in by_slot.items():
            slot = source_tools.group_start(int(target["animationId"], 16), target["layout"]) + group * 5 + direction
            offset, length, _ = struct.unpack_from("<iii", index, slot * 12)
            if offset < 0 or length <= 0:
                raise ValueError(f"Missing {target['graphic']} MUL slot {slot}")
            stream.seek(offset)
            decoded = source_tools.decode(stream.read(length))
            rows.sort(key=lambda row: row["frame"])
            if len(rows) != len(decoded):
                raise ValueError(f"Stale frame count in {target['graphic']} {group}/{direction}")
            for frame, (image, center_x, center_y) in zip(rows, decoded, strict=True):
                original = Image.open(source_dir / frame["file"]).convert("RGBA")
                if (frame["width"], frame["height"], frame["centerX"], frame["centerY"]) != (
                    image.width, image.height, center_x, center_y
                ) or image.tobytes() != original.tobytes():
                    raise ValueError(f"Stale source frame {target['graphic']} {key(frame)}")


def paint_cells(plan: dict, source_dir: Path, output: Path):
    result = {}
    for board in plan["boards"]:
        path = output / board["paintedBoard"]
        if not path.is_file():
            raise FileNotFoundError(f"Missing painted board: {path}")
        with Image.open(path) as file:
            if file.mode != "RGBA":
                raise ValueError(f"Board is not RGBA: {path}")
            normalized = np.asarray(file.resize((1024, 1024), Image.Resampling.LANCZOS))
        board_hash = sha(path.read_bytes())
        for cell in board["cells"]:
            frame_key = key(cell)
            source = Image.open(source_dir / cell["sourceFile"]).convert("RGBA")
            x, y, width, height = cell["crop"]
            crop = Image.fromarray(normalized[y:y+height, x:x+width]).resize(
                (source.width * 4, source.height * 4), Image.Resampling.LANCZOS)
            crop_rgba = np.asarray(crop)
            hd4, coverage = side.compose_flight(crop_rgba, source)
            mask_record = None
            mask_path = output / "mask-exceptions" / filename("0x003D", cell)
            if mask_path.is_file():
                with Image.open(mask_path) as file:
                    if file.mode != "L" or file.size != crop.size:
                        raise ValueError(f"Invalid local alpha exception: {mask_path}")
                    extra = np.asarray(file).copy()
                source_alpha = np.asarray(source.getchannel("A").resize(
                    crop.size, Image.Resampling.NEAREST))
                added = extra > 0
                if np.any(added & (source_alpha > 0)) or np.any(extra > crop_rgba[..., 3]):
                    raise ValueError(f"Alpha exception exceeds painted source-free area: {mask_path}")
                hd4[added, :3] = crop_rgba[added, :3]
                hd4[added, 3] = extra[added]
                mask_record = {"file": mask_path.relative_to(output).as_posix(),
                               "sha256": sha(mask_path.read_bytes()),
                               "added4xPixels": int(np.count_nonzero(added))}
            result[frame_key] = (Image.fromarray(hd4), None, crop, coverage,
                                 board["paintedBoard"], board_hash, cell["crop"], mask_record)
    if len(result) != plan["frameCount"]:
        raise ValueError("Duplicate or missing board cell keys")
    return result


def relative_path(path: Path, base: Path) -> str:
    return Path(os.path.relpath(path, base)).as_posix()


def save_frame(output: Path, graphic: str, frame: dict, images,
               source_reference: str, source_dir: Path):
    hd4, hd2, pre_mask, coverage, board_path, board_hash, crop, mask_record = images
    if hd2 is None:
        hd2 = hd4.resize((hd4.width // 2, hd4.height // 2), Image.Resampling.BOX)
    directory = output / graphic
    basename = filename(graphic, frame)
    relative = Path(f"group-{frame['group']:02d}/direction-{frame['direction']}") / basename
    for density, image in ((4, hd4), (2, hd2)):
        path = directory / f"frames-{density}x" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path)
    pre_path = None
    if pre_mask is not None:
        pre_path = Path("stages/pre-mask-4x") / relative
        destination = directory / pre_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        pre_mask.save(destination)
    return {
        "graphic": graphic, "animationId": source_reference,
        "group": frame["group"], "direction": frame["direction"], "frame": frame["frame"],
        "source": relative_path(source_dir / frame["file"], directory),
        "width": frame["width"], "height": frame["height"],
        "centerX": frame["centerX"], "centerY": frame["centerY"],
        "4x": {"file": f"frames-4x/{relative}", "size": [frame["width"]*4, frame["height"]*4],
               "center": [frame["centerX"]*4, frame["centerY"]*4]},
        "2x": {"file": f"frames-2x/{relative}", "size": [frame["width"]*2, frame["height"]*2],
               "center": [frame["centerX"]*2, frame["centerY"]*2]},
        "preMask4x": str(pre_path) if pre_path else None,
        "board": board_path, "boardSha256": board_hash,
        "boardCrop": crop, "directBoardCoverage": coverage,
        "maskException": mask_record,
    }


def build(data_dir: Path, workspace: Path, previous: Path, side_v1: Path,
          output: Path):
    targets = source_targets(workspace)
    source_dir = workspace / "source"
    for graphic in GRAPHICS:
        validate_mul(data_dir, targets[graphic], source_dir)
    plan = json.loads((output / "0x003D-board-plan.json").read_text())
    if plan["frameCount"] != 435 or plan["graphic"] != "0x003D":
        raise ValueError("Unexpected board plan")
    painted = paint_cells(plan, source_dir, output)
    by_graphic = {}
    donor_by_pixels = {}
    for graphic in GRAPHICS:
        target = targets[graphic]
        rows = []
        for frame in target["frames"]:
            frame_key = key(frame)
            source = Image.open(source_dir / frame["file"]).convert("RGBA")
            pixel_key = sha(source.tobytes())
            if graphic == "0x003D":
                if frame_key in painted:
                    candidate = painted[frame_key]
                    origin = "current frame's painted board"
                else:
                    action = "walk" if frame_key[:2] == (0, 2) else "flight"
                    old = side_v1 / graphic / action
                    base = filename(graphic, frame)
                    hd4 = Image.open(old / f"hd-4x/{base}").convert("RGBA")
                    hd2 = Image.open(old / f"hd-2x/{base}").convert("RGBA")
                    candidate = (hd4, hd2, None, None, str(old), None, None, None)
                    origin = "approved side motion board from v1"
                donor_by_pixels[pixel_key] = (frame_key, candidate)
            else:
                if pixel_key not in donor_by_pixels:
                    raise ValueError(f"No 0x003D painted pose matches 0x0249 {frame_key}")
                donor_key, reference = donor_by_pixels[pixel_key]
                candidate = reference
                origin = f"identical 0x003D source pose {donor_key}; original 0x0249 anchor retained"
            row = save_frame(output, graphic, frame, candidate,
                             target["animationId"], source_dir)
            row["colorOrigin"] = origin
            rows.append(row)
        manifest = {"assetVersion": VERSION, "graphic": graphic,
                    "animationId": target["animationId"], "storage": target["source"] + ".mul",
                    "frameCount": len(rows), "runtimeImported": False, "frames": rows}
        destination = output / graphic / "manifest.json"
        destination.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        by_graphic[graphic] = manifest
        print(graphic, len(rows), "frames")
    for graphic in GRAPHICS:
        target = targets[graphic]
        rows = by_graphic[graphic]["frames"]
        selected = defaultdict(list)
        for row in rows:
            selected[row["group"], row["direction"]].append(row)
        sequences = []
        for (group, direction), frames in sorted(selected.items()):
            frames.sort(key=lambda frame: frame["frame"])
            entries = []
            for row in frames:
                base = f"group-{group:02d}/direction-{direction}/frame-{row['frame']:02d}.png"
                original_source = next(f["file"] for f in target["frames"] if key(f)==key(row))
                entries.append({
                    "frame": row["frame"], "center": [row["centerX"], row["centerY"]],
                    "size": [row["width"], row["height"]],
                    "images": [relative_path(source_dir / original_source, output / graphic),
                               relative_path(previous / graphic / "frames-2x" / base,
                                             output / graphic),
                               row["2x"]["file"]],
                })
            labels = full.ACTIONS if graphic == "0x003D" else mounted.ACTIONS
            sequences.append({"group": group, "direction": direction,
                              "name": labels[group], "frames": entries})
        viewer.write_previews(output / graphic, sequences, data_dir / "hues.mul",
                              title=f"{graphic} 全动作高清动画评审",
                              representatives={(0,2): "walk-side" if graphic=="0x003D" else "flight-side",
                                               (19,2): "flight-side"} if graphic=="0x003D" else {(0,2): "flight-side"},
                              baseline_label="Previous HD", baseline_page_label="旧版高清",
                              gif_hue=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("previous", type=Path)
    parser.add_argument("side_v1", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.data_dir, args.workspace, args.previous, args.side_v1, args.output)
