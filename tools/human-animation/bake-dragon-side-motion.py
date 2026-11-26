"""Build a review-only side walk/flight pack for GraphIDs 0x003D and 0x0249.

Flight RGB comes only from the three painted per-pose boards. MUL pixels supply
the silhouette, material-region class, source geometry, and animation order.
The approved ten-cell walk board bake is reused byte-for-byte.
"""

from __future__ import annotations

import argparse
import hashlib
from importlib import import_module
import json
from pathlib import Path
import struct

import cv2
import numpy as np
from PIL import Image, ImageDraw


source_tools = import_module("export-player-source")

SEQUENCES = (
    ("0x003D", "walk", 0x003D, "anim", "high", 0),
    ("0x003D", "flight", 0x003D, "anim", "high", 19),
    ("0x0249", "mounted-flight", 0x00DD, "anim5", "low", 0),
)
BOARD_LOOKUP = {**{i: ("a", i) for i in range(4)},
                **{i: ("b", i - 4) for i in range(4, 8)},
                **{i: ("c", i - 8) for i in range(8, 10)}}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decode_sequence(data_dir: Path, animation_id: int, filebase: str,
                    layout: str, group: int):
    slot = source_tools.group_start(animation_id, layout) + group * 5 + 2
    index = (data_dir / f"{filebase}.idx").read_bytes()
    offset, length, _ = struct.unpack_from("<iii", index, slot * 12)
    if offset < 0 or length <= 0:
        raise ValueError(f"Missing MUL slot {slot} in {filebase}")
    with (data_dir / f"{filebase}.mul").open("rb") as stream:
        stream.seek(offset)
        block = stream.read(length)
    return source_tools.decode(block), slot, sha(block)


def board_cell(board: np.ndarray, source: Image.Image, frame_number: int):
    """Map one normalized board cell back to the exact source crop at 4x."""
    position = BOARD_LOOKUP[frame_number][1]
    width, height = source.size
    scale = min(464 / width, 464 / height)
    pw, ph = round(width * scale), round(height * scale)
    x = (position % 2) * 512 + (512 - pw) // 2
    y = (position // 2) * 512 + (512 - ph) // 2
    crop = Image.fromarray(board[y:y + ph, x:x + pw], "RGBA")
    return np.asarray(crop.resize((width * 4, height * 4), Image.Resampling.LANCZOS)), (x, y, pw, ph)


def material_classes(rgb: np.ndarray):
    red, green, blue = np.moveaxis(rgb.astype(np.float32), 2, 0)
    classes = np.zeros(red.shape, np.uint8)  # scales, wing bones, dark body
    classes[(green > .44 * red) & (blue > .20 * red)] = 1  # membrane
    classes[(green > .63 * red) & (blue > .46 * red) & (red > 106)] = 2  # horn/claw
    return classes


def nearest_color(seed: np.ndarray, pigment: np.ndarray):
    if not seed.any():
        raise ValueError("Painted cell has no usable donor pixels")
    _, labels = cv2.distanceTransformWithLabels(
        1 - seed.astype(np.uint8), cv2.DIST_L2, 5,
        labelType=cv2.DIST_LABEL_PIXEL,
    )
    colors = np.vstack(([[0, 0, 0]], pigment[seed])).astype(np.float32)
    return colors[labels]


def compose_flight(board_crop: np.ndarray, source: Image.Image):
    size = (source.width * 4, source.height * 4)
    source_rgb = np.asarray(source.convert("RGB").resize(size, Image.Resampling.NEAREST))
    source_alpha = np.asarray(source.getchannel("A").resize(size, Image.Resampling.NEAREST))
    visible = source_alpha > 0
    painted = board_crop[..., 3] >= 192
    pigment = board_crop[..., :3]
    direct = visible & painted
    rgb = nearest_color(painted, pigment)
    rgb[direct] = pigment[direct]
    # Only pixels missing from the corresponding painted cell are filled.
    # The source RGB merely selects a membrane, body, or horn donor class.
    source_type = material_classes(source_rgb)
    painted_type = material_classes(pigment)
    missing = visible & ~painted
    for kind in range(3):
        donor = painted & (painted_type == kind)
        target = missing & (source_type == kind)
        if donor.any() and target.any():
            chosen = nearest_color(donor, pigment)
            rgb[target] = chosen[target]
    result = np.zeros((*source_alpha.shape, 4), np.uint8)
    result[..., :3] = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
    result[..., 3] = source_alpha
    result[~visible, :3] = 0
    return result, round(float(direct.sum() / max(visible.sum(), 1)), 6)


def add_sprite(canvas: Image.Image, image: Image.Image, center_x: int,
               center_y: int, origin: tuple[int, int], density: int):
    sprite = image if density == 2 else image.resize(
        (image.width * 2, image.height * 2), Image.Resampling.NEAREST)
    canvas.alpha_composite(sprite, (
        origin[0] - center_x * 2,
        origin[1] - (image.height // density + center_y) * 2,
    ))


def hue_2944_palette(data_dir: Path):
    hue = 2944 - 1
    contents = (data_dir / "hues.mul").read_bytes()
    values = struct.unpack_from("<32H", contents, (hue // 8) * 708 + 4 + (hue % 8) * 88)
    return [[(color >> shift & 31) * 255 // 31 for shift in (10, 5, 0)]
            for color in values]


def apply_hue(image: Image.Image, palette: list[list[int]]):
    red = image.getchannel("R")
    channels = [red.point([palette[value // 8][channel] for value in range(256)])
                for channel in range(3)]
    return Image.merge("RGBA", (*channels, image.getchannel("A")))


def make_previews(sequence_dir: Path, rows: list[dict], label: str,
                  palette: list[list[int]]):
    original_frames = []
    painted_frames = []
    for row in rows:
        source = Image.open(sequence_dir / row["sourceFile"]).convert("RGBA")
        hd = Image.open(sequence_dir / row["hd2x"]["file"]).convert("RGBA")
        assert hd.size == (source.width * 2, source.height * 2)
        original_frames.append(source)
        painted_frames.append(hd)
    left = min(-row["centerX"] * 2 for row in rows)
    right = max((row["width"] - row["centerX"]) * 2 for row in rows)
    top = min(-(row["height"] + row["centerY"]) * 2 for row in rows)
    bottom = max(-row["centerY"] * 2 for row in rows)
    panel_w = max(730, right - left + 90)
    panel_h = max(600, bottom - top + 100)
    origin = (45 - left, 60 - top)
    for dyed in (False, True):
        frames = []
        for number, (row, original, painted) in enumerate(
            zip(rows, original_frames, painted_frames, strict=True)
        ):
            source = apply_hue(original, palette) if dyed else original
            hd = apply_hue(painted, palette) if dyed else painted
            sheet = Image.new("RGBA", (panel_w * 2, panel_h), (24, 27, 32, 255))
            for panel, sprite, density in ((0, source, 1), (1, hd, 2)):
                layer = Image.new("RGBA", (panel_w, panel_h), (0, 0, 0, 0))
                add_sprite(layer, sprite, row["centerX"], row["centerY"],
                           origin, density)
                sheet.alpha_composite(layer, (panel * panel_w, 0))
            d = ImageDraw.Draw(sheet)
            d.line((panel_w, 0, panel_w, panel_h), fill=(95, 95, 95, 255), width=2)
            suffix = "  |  HUE 2944" if dyed else ""
            d.text((20, 18), f"{label}  |  ORIGINAL MUL  |  frame {number:02d}{suffix}", fill="white")
            d.text((panel_w + 20, 18), f"{label}  |  HD 2x  |  frame {number:02d}{suffix}", fill="white")
            frames.append(sheet.convert("RGB"))
        tag = "-hue-2944" if dyed else ""
        preview = sequence_dir / f"{label}-original-vs-hd-2x{tag}.gif"
        frames[0].save(preview, save_all=True, append_images=frames[1:],
                       duration=100, loop=0, optimize=False)
        for number in ((4,) if dyed else (0, 4, 7)):
            frames[number].save(sequence_dir / f"{label}-compare-frame-{number:02d}{tag}.png")


def run(data_dir: Path, workspace: Path, output: Path):
    approved = workspace / "dragon-walk-board-first-review"
    painted_boards = output / "0x003D/flight/boards"
    boards = {}
    for letter in "abc":
        path = painted_boards / f"0x003D-flight-board-{letter}-painted.png"
        with Image.open(path) as image:
            if image.mode != "RGBA":
                raise ValueError(f"Board must be RGBA: {path}")
            boards[letter] = np.asarray(image.resize((1024, 1024), Image.Resampling.LANCZOS))

    manifests = {}
    shared_flight = {}
    palette = hue_2944_palette(data_dir)
    for graphic, action, anim_id, filebase, layout, group in SEQUENCES:
        seq_dir = output / graphic / action
        seq_dir.mkdir(parents=True, exist_ok=True)
        frames, slot, block_hash = decode_sequence(data_dir, anim_id, filebase, layout, group)
        if len(frames) != 10:
            raise ValueError(f"Expected 10 source frames for {graphic} {action}")
        rows = []
        for number, (source, cx, cy) in enumerate(frames):
            stem = f"{graphic}-g{group:02d}-d2-f{number:02d}"
            source_path = Path("source") / f"{stem}.png"
            source_file = seq_dir / source_path
            source_file.parent.mkdir(exist_ok=True)
            source.save(source_file)
            if action == "walk":
                original_stem = f"frame-{number:02d}.png"
                hd4 = Image.open(approved / "frames-4x" / original_stem).convert("RGBA")
                hd2 = Image.open(approved / "frames-2x" / original_stem).convert("RGBA")
                coverage = None
                board_name = "../../../player-hd-v1/dragon-walk-locked-grid-review/painted-grid.png"
                board_cell_rect = None
                color_source = "approved 0x003D ten-cell walk board bake"
            elif action == "flight":
                letter = BOARD_LOOKUP[number][0]
                crop, board_cell_rect = board_cell(boards[letter], source, number)
                pre_mask = Image.fromarray(crop)
                pixels, coverage = compose_flight(crop, source)
                hd4 = Image.fromarray(pixels)
                hd2 = hd4.resize((source.width * 2, source.height * 2), Image.Resampling.BOX)
                board_name = f"boards/0x003D-flight-board-{letter}-painted.png"
                color_source = "painted flight board cell only"
                shared_flight[number] = (hd4.copy(), hd2.copy())
            else:
                unmounted = Image.open(output / "0x003D/flight/source" /
                    f"0x003D-g19-d2-f{number:02d}.png").convert("RGBA")
                if source.tobytes() != unmounted.tobytes():
                    raise ValueError(f"0x0249 frame {number} differs from 0x003D flight")
                hd4, hd2 = shared_flight[number]
                flight_row = manifests["0x003D/flight"]["frames"][number]
                coverage = flight_row["directBoardCoverage"]
                board_name = "../../0x003D/flight/" + flight_row["paintBoard"]
                board_cell_rect = flight_row["boardCellCrop"]
                color_source = "same painted cell as 0x003D flight; source pixels identical"
                pre_mask = Image.open(output / "0x003D/flight/stages/pre-mask-4x" /
                    f"0x003D-g19-d2-f{number:02d}.png").convert("RGBA")
            if action != "walk":
                stage_file = seq_dir / f"stages/pre-mask-4x/{stem}.png"
                stage_file.parent.mkdir(parents=True, exist_ok=True)
                pre_mask.save(stage_file)
            for density, image in ((4, hd4), (2, hd2)):
                if image.size != (source.width * density, source.height * density):
                    raise ValueError(f"Wrong {density}x dimensions: {stem}")
                destination = seq_dir / f"hd-{density}x/{stem}.png"
                destination.parent.mkdir(exist_ok=True)
                image.save(destination)
            rows.append({
                "graphic": graphic, "animationId": f"0x{anim_id:04X}",
                "group": group, "direction": 2, "frame": number,
                "sourceFile": str(source_path), "sourceSha256": sha(source_file.read_bytes()),
                "width": source.width, "height": source.height,
                "centerX": cx, "centerY": cy,
                "hd4x": {"file": f"hd-4x/{stem}.png", "width": source.width * 4,
                         "height": source.height * 4, "centerX": cx * 4, "centerY": cy * 4},
                "hd2x": {"file": f"hd-2x/{stem}.png", "width": source.width * 2,
                         "height": source.height * 2, "centerX": cx * 2, "centerY": cy * 2},
                "paintBoard": board_name,
                "paintBoardSha256": sha((seq_dir / board_name).read_bytes()),
                "boardCellCrop": board_cell_rect,
                "preMask4x": None if action == "walk" else f"stages/pre-mask-4x/{stem}.png",
                "directBoardCoverage": coverage, "colorSource": color_source,
            })
        label = f"{graphic}-{action}"
        manifest = {"version": "1.0.0-review", "graphic": graphic,
                    "animationId": f"0x{anim_id:04X}", "storage": f"{filebase}.mul",
                    "slot": slot, "mulBlockSha256": block_hash,
                    "group": group, "direction": 2, "frameCount": len(rows),
                    "runtimeImported": False, "frames": rows}
        (seq_dir / f"{label}-manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        manifests[f"{graphic}/{action}"] = manifest
        make_previews(seq_dir, rows, label, palette)
        print(label, "direct coverage", [row["directBoardCoverage"] for row in rows])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.data_dir, args.workspace, args.output)
