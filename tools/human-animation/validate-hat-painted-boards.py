"""Audit 0x1718 painted-board provenance, source geometry and both densities."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(root: Path):
    baker_path = Path(__file__).with_name("bake-hat-painted-boards.py")
    spec = importlib.util.spec_from_file_location("hat_board_baker", baker_path)
    baker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(baker)
    plan = json.loads((root / "board-plan.json").read_text())
    generation = json.loads((root / "generation-log.json").read_text())
    source = json.loads((root / "source/source-manifest.json").read_text())["targets"][0]
    target = json.loads((root / "0x1718/manifest.json").read_text())
    if plan["method"] != "画格动画帧" or plan["graphic"] != "0x1718":
        raise ValueError("Wrong painted-board plan")
    if target["runtimeGraphic"] != "0x0199" or target["frameCount"] != 1050:
        raise ValueError("Incomplete runtime target")
    if plan["boardCount"] != 66 or len(plan["boards"]) != 66:
        raise ValueError("Incomplete board set")
    generation_rows = {b["boardId"]: b for b in generation["boards"]}
    if len(generation_rows) != 66:
        raise ValueError("Incomplete generation log")
    if sha(root / plan["master"]) != plan["masterSha256"]:
        raise ValueError("Appearance master changed")
    cells = {}
    for board in plan["boards"]:
        source_board = root / board["sourceBoard"]
        painted_board = root / board["paintedBoard"]
        generated = generation_rows[board["boardId"]]
        if generated["paintedSha256"] != sha(painted_board) or \
                generated["sourceSha256"] != sha(source_board) or \
                generated["promptFamily"] not in generation["promptFamilies"]:
            raise ValueError(f"Generation record drift: {board['boardId']}")
        if sha(source_board) != board["sourceBoardSha256"]:
            raise ValueError(f"Source board drift: {source_board}")
        with Image.open(painted_board) as image:
            if image.mode != "RGBA" or min(image.size) < 1024:
                raise ValueError(f"Bad painted board: {painted_board}")
            image.verify()
        for cell in board["cells"]:
            key = cell["group"], cell["direction"], cell["frame"]
            if key in cells:
                raise ValueError(f"Duplicate painted cell: {key}")
            cells[key] = board, cell
    source_rows = {(x["group"], x["direction"], x["frame"]): x for x in source["frames"]}
    rows = {(x["group"], x["direction"], x["frame"]): x for x in target["frames"]}
    if len(rows) != 1050 or set(rows) != set(source_rows) or set(cells) != set(rows):
        raise ValueError("Source, painted and output frame indexes differ")
    board_sha = {b["paintedBoard"]: sha(root / b["paintedBoard"]) for b in plan["boards"]}
    blue = visible = empty = 0
    for key, row in rows.items():
        board, cell = cells[key]
        original = source_rows[key]
        if row["board"] != f"../{board['paintedBoard']}" or \
                row["boardSha256"] != board_sha[board["paintedBoard"]] or \
                row["boardCrop"] != cell["crop"]:
            raise ValueError(f"Painted-board provenance drift: {key}")
        source_path = root / "source" / original["file"]
        if row["sourceSha256"] != sha(source_path) or row["sourceSha256"] != cell["sourceSha256"]:
            raise ValueError(f"Source pose drift: {key}")
        with Image.open(source_path) as image:
            src = image.convert("RGBA")
        if (row["width"], row["height"], row["centerX"], row["centerY"]) != (
                src.width, src.height, original["centerX"], original["centerY"]):
            raise ValueError(f"Original crop or anchor drift: {key}")
        outputs = {}
        for density in (4, 2):
            record = row[f"{density}x"]
            basename = f"0x1718-g{key[0]:02d}-d{key[1]}-f{key[2]:02d}.png"
            if Path(record["file"]).name != basename or \
                    record["size"] != [src.width * density, src.height * density] or \
                    record["center"] != [row["centerX"] * density, row["centerY"] * density]:
                raise ValueError(f"GraphID, size or anchor mismatch: {key}")
            with Image.open(root / "0x1718" / record["file"]) as image:
                if image.mode != "RGBA" or list(image.size) != record["size"]:
                    raise ValueError(f"Bad frame PNG: {key}")
                outputs[density] = image.copy()
        a4 = np.asarray(outputs[4])
        alpha = np.asarray(src.getchannel("A").resize(outputs[4].size, Image.Resampling.NEAREST))
        if not np.array_equal(a4[..., 3], alpha):
            raise ValueError(f"Source alpha drift: {key}")
        if row["2xPrefilterSigma"] != baker.TWO_X_PREFILTER_SIGMA or \
                outputs[2].tobytes() != baker.downsample_2x(outputs[4]).tobytes():
            raise ValueError(f"2x is not derived from 4x: {key}")
        if not np.array_equal(np.asarray(outputs[2])[..., 3],
                              np.asarray(src.getchannel("A").resize(outputs[2].size,
                                        Image.Resampling.NEAREST))):
            raise ValueError(f"2x source alpha drift: {key}")
        if np.any(a4[alpha == 0, :3]):
            raise ValueError(f"Transparent RGB is not clear: {key}")
        opaque = alpha > 127
        blue += int(np.count_nonzero(opaque & (a4[..., 2].astype(int) > a4[..., 0].astype(int) + 55)))
        visible += int(np.count_nonzero(opaque))
        empty += not opaque.any()
        if row["directBoardCoverage"] < .65:
            raise ValueError(f"Low paint coverage: {key}")
    if blue:
        raise ValueError(f"Blue generator artifact entered visible hat: {blue} pixels")
    print(f"Validated {len(rows)} painted hat frames, 66 boards, {empty} empty frames; "
          f"mean direct coverage {sum(x['directBoardCoverage'] for x in rows.values())/len(rows):.3f}; "
          f"{visible} visible 4x pixels, no blue artifacts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    audit(parser.parse_args().workspace)
