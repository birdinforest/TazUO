"""Compare cool, dark spots in the near-leg region and verify frame geometry."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def read(path):
    with Image.open(path) as image:
        return np.array(image.convert("RGBA"))


def spot_mask(image, source):
    h, w = image.shape[:2]
    original = cv2.resize(source, (w, h), interpolation=cv2.INTER_LINEAR)
    sr, sg, sb, opacity = np.moveaxis(original.astype(np.float32), 2, 0)
    red, green, blue, alpha = np.moveaxis(image.astype(np.float32), 2, 0)
    ratio = np.clip((green + blue)*127.5/np.maximum(red, 1), 0, 255).astype(np.uint8)
    red_median = cv2.medianBlur(image[..., 0].copy(), 23).astype(np.float32)
    ratio_median = cv2.medianBlur(ratio, 23).astype(np.float32)
    scales = (opacity >= 253) & (alpha == 255) & (sr > 100) & (sg < .52*sr) & (sb < .40*sr)
    return scales & (red_median - red >= 15) & (ratio - ratio_median >= 8)


def count_spots(image, source, *, whole=False):
    h, w = image.shape[:2]
    suspicious = spot_mask(image, source)
    thigh = np.s_[int(.60*h):int(.87*h), int(.43*w):int(.60*w)]
    return int(suspicious.sum() if whole else suspicious[thigh].sum())


def compare(source_dir, before, after):
    previous, current = [json.loads((folder/"manifest.json").read_text())["frames"]
                         for folder in (before, after)]
    rows = []
    if len(previous) != 10 or len(current) != 10:
        raise ValueError("Expected ten frames per cycle")
    for index, (old, new) in enumerate(zip(previous, current, strict=True)):
        if any(f["frame"] != index or (f["group"], f["direction"]) != (0, 2) for f in (old, new)):
            raise ValueError(f"Wrong frame order at {index}")
        source = read(source_dir/f"frame-{index:02d}.png")
        for density in ("2x", "4x"):
            left, right = old[density], new[density]
            a, b = read(before/left["file"]), read(after/right["file"])
            if left["size"] != right["size"] or left["center"] != right["center"]:
                raise ValueError(f"Geometry changed at {index}/{density}")
            if not np.array_equal(a[..., 3], b[..., 3]):
                raise ValueError(f"Transparency changed at {index}/{density}")
        rows.append({"frame": index, "before": count_spots(a, source), "after": count_spots(b, source)})
    print(json.dumps(rows, indent=2))
    if any(row["after"] for row in rows):
        raise SystemExit("Near-leg gray-spot check still has hits")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    compare(args.source, args.before, args.after)
