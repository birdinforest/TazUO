"""Validate the complete source-locked equipment board delivery."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(root: Path) -> None:
    source_root = root / "source"
    source = json.loads((source_root / "source-manifest.json").read_text())
    plan = json.loads((root / "board-plan.json").read_text())
    run = json.loads((root / "run-manifest.json").read_text())
    if run["inputSha256"] != sha(source_root / "source-manifest.json"):
        raise ValueError("Source manifest has changed")
    if plan["frameCount"] != 3150 or plan["boardCount"] != len(plan["boards"]):
        raise ValueError("Incomplete board plan")
    board_cells = {}
    board_hashes = {}
    for board in plan["boards"]:
        board_path = root / board["paintedBoard"]
        with Image.open(board_path) as image:
            if image.mode != "RGBA" or image.size != (1024, 1024):
                raise ValueError(f"Bad board: {board_path}")
            board_pixels = np.asarray(image)
        board_hashes[board["paintedBoard"]] = sha(board_path)
        with Image.open(root / board["sourceBoard"]) as image:
            if image.mode != "RGBA" or image.size != (1024, 1024):
                raise ValueError(f"Bad source board: {board['sourceBoard']}")
        for cell in board["cells"]:
            key = (board["graphic"], cell["group"], cell["direction"], cell["frame"])
            if key in board_cells:
                raise ValueError(f"Duplicate board cell: {key}")
            x, y, width, height = cell["crop"]
            board_cells[key] = (board["paintedBoard"], cell["crop"],
                                board_pixels[y:y+height, x:x+width].copy(), cell)
    count = 0
    transparent = 0
    for target in source["targets"]:
        graphic = target["graphic"]
        manifest = json.loads((root / graphic / "manifest.json").read_text())
        if manifest["graphic"] != graphic or manifest["runtimeGraphic"] != target["animationId"]:
            raise ValueError(f"Wrong runtime mapping: {graphic}")
        if len(target["frames"]) != manifest["frameCount"] or len(manifest["frames"]) != 1050:
            raise ValueError(f"Incomplete frame list: {graphic}")
        source_rows = {(r["group"], r["direction"], r["frame"]): r for r in target["frames"]}
        if len(source_rows) != 1050:
            raise ValueError(f"Duplicate source frames: {graphic}")
        for row in manifest["frames"]:
            key = (row["group"], row["direction"], row["frame"])
            original = source_rows[key]
            board_path, crop, painted, cell = board_cells[(graphic, *key)]
            if row["board"] != f"../{board_path}" or row["boardCrop"] != crop:
                raise ValueError(f"Frame-to-board mapping drift: {graphic} {key}")
            if row["boardSha256"] != board_hashes[board_path]:
                raise ValueError(f"Board hash drift: {graphic} {key}")
            source_path = source_root / original["file"]
            if cell["sourceSha256"] != sha(source_path):
                raise ValueError(f"Source image drift: {graphic} {key}")
            with Image.open(source_path) as image:
                src = image.convert("RGBA")
            if (row["width"], row["height"], row["centerX"], row["centerY"]) != (
                    src.width, src.height, original["centerX"], original["centerY"]):
                raise ValueError(f"Crop/anchor drift: {graphic} {key}")
            outputs = {}
            for density in (4, 2):
                variant = row[f"{density}x"]
                path = root / graphic / variant["file"]
                if path.name != f"{graphic}-g{key[0]:02d}-d{key[1]}-f{key[2]:02d}.png":
                    raise ValueError(f"GraphID filename missing: {path}")
                with Image.open(path) as image:
                    if image.mode != "RGBA" or list(image.size) != variant["size"]:
                        raise ValueError(f"Bad RGBA frame: {path}")
                    outputs[density] = image.copy()
                if variant["size"] != [src.width * density, src.height * density] or \
                        variant["center"] != [row["centerX"] * density, row["centerY"] * density]:
                    raise ValueError(f"Density/anchor drift: {path}")
            hd4 = np.asarray(outputs[4])
            expected_alpha = np.asarray(src.getchannel("A").resize(outputs[4].size, Image.Resampling.NEAREST))
            if not np.array_equal(hd4[..., 3], expected_alpha):
                raise ValueError(f"Source alpha differs: {graphic} {key}")
            mask = expected_alpha > 0
            if not np.array_equal(hd4[mask, :3], painted[mask, :3]):
                raise ValueError(f"Visible RGB differs from its painted board cell: {graphic} {key}")
            if np.any(hd4[~mask, :3]):
                raise ValueError(f"Transparent pixels retain RGB: {graphic} {key}")
            if outputs[2].tobytes() != outputs[4].resize(outputs[2].size, Image.Resampling.BOX).tobytes():
                raise ValueError(f"2x did not derive from 4x: {graphic} {key}")
            transparent += not mask.any()
            count += 1
    if len(board_cells) != count:
        raise ValueError("Orphan board cells")
    print(f"Validated {count} frames, {len(plan['boards'])} boards, {transparent} original empty frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    validate(parser.parse_args().workspace)
