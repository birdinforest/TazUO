"""Cut the registered Skara chopping station against the in-game ground depth."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("master", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    resources = json.loads(args.catalog.read_text())["resources"]
    center_x, center_y = 6916, 204
    size = (536, 572)
    scale = 4
    master = Image.open(args.master).convert("RGBA")
    if master.size != size:
        raise ValueError(f"Expected registered master of size {size}")
    pixels = np.array(master)
    y, x = np.indices((size[1], size[0]), dtype=np.float32) + 0.5
    graphics = range(0x1274, 0x127D)

    ground = np.full(x.shape, -99, dtype=np.int16)
    pieces = []
    for resource in resources:
        graphic = resource["graphic_decimal"]
        land = resource["kind"] == "land"
        if not land and (resource["kind"] != "static" or graphic not in graphics):
            continue
        for instance in resource.get("instances", []):
            dx, dy = instance["x"] - center_x, instance["y"] - center_y
            if max(abs(dx), abs(dy)) > (3 if land else 1):
                continue
            if instance["z"] != 0:
                raise ValueError("The Skara chopping station slicer expects flat ground at Z=0")
            row = dx + dy
            left = (45 + (dx - dy) * 22) * scale
            top = (55 + row * 22) * scale
            if land:
                diamond = abs(x - (left + 88)) + abs(y - (top + 88)) <= 88
                ground[diamond] = np.maximum(ground[diamond], row)
            else:
                width, height = resource["width"], resource["height"]
                top_left_x = left + (22 - width // 2) * scale
                top_left_y = top + (44 - height) * scale
                pieces.append((graphic, row, top_left_x, top_left_y, width * scale, height * scale))

    if sorted(piece[0] for piece in pieces) != list(graphics):
        raise ValueError("Expected exactly the nine original map placements")
    if np.any(ground[pixels[:, :, 3] > 0] == -99):
        raise ValueError("Ground coverage is missing below the registered master")

    pieces.sort()
    scores = []
    for _, row, left, top, width, height in pieces:
        contains = (x >= left) & (x < left + width) & (y >= top) & (y < top + height)
        # Ground uses row + .49, statics row + .50. Pick the nearest
        # eligible depth, with a spatial tie-break for pieces on the same row.
        distance = abs(x - (left + 88)) + abs(y - (top + height / 2))
        scores.append(np.where(contains & (row >= ground), 1000 * (row - ground) + distance, np.inf))
    score = np.stack(scores)
    owner = np.argmin(score, axis=0)
    unsupported = ~np.isfinite(score.min(axis=0)) & (pixels[:, :, 3] > 0)
    # The registered outline extends fractionally beyond the drawable footprint.
    # Reject a fit that would trim more than a tiny fraction of its coverage.
    removed = int(np.count_nonzero(unsupported))
    if removed > np.count_nonzero(pixels[:, :, 3]) * .002:
        raise ValueError(f"{removed} visible pixels have no valid depth and slice")
    pixels[unsupported] = 0
    args.output.mkdir(parents=True, exist_ok=True)
    for index, (graphic, row, left, top, width, height) in enumerate(pieces):
        rect = np.s_[top:top + height, left:left + width]
        primary = (owner == index) & np.isfinite(score[index])
        nearby = Image.fromarray(primary).convert("L").filter(ImageFilter.MaxFilter(9))
        # Duplicate only fully opaque ink, at a depth that still passes ground.
        # Leave fractional alpha to one owner so slices cannot darken an edge.
        overlap = (np.asarray(nearby) > 0) & (pixels[:, :, 3] == 255) & (ground <= row)
        tile = pixels[rect].copy()
        tile[~(primary | overlap)[rect]] = 0
        if not np.any(tile[:, :, 3]):
            raise ValueError(f"{graphic:04X} has no visible pixels after slicing")
        Image.fromarray(tile).save(args.output / f"{graphic:04X}.png", optimize=True)

    for order in (pieces, reversed(pieces)):
        composite = Image.new("RGBA", size)
        for graphic, _, left, top, _, _ in order:
            with Image.open(args.output / f"{graphic:04X}.png") as piece:
                composite.alpha_composite(piece, (left, top))
        if composite.tobytes() != pixels.tobytes():
            raise ValueError("Slices did not reconstruct the depth-valid master")
    print(f"Nine depth-aware slices reconstructed in both orders. Trimmed {removed} boundary pixels.")


if __name__ == "__main__":
    main()
