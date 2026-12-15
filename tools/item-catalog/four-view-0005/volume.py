#!/usr/bin/env python3
"""Intersect the saved orthographic masks in metric coordinates, with separate end contacts."""
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "art/item/0005-four-view-v1"
BOUNDS = [[-.034, -.078, -.192], [.562, 1.65, .192]]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def signed_mask(name, domain):
    pixels_per_m = 550
    original = cv2.imread(str(OUT / "views" / name), cv2.IMREAD_GRAYSCALE)
    if original is None:
        raise ValueError(f"Missing {name}")
    (lo_u, hi_u), (lo_v, hi_v) = domain
    w = round((hi_u - lo_u) * pixels_per_m)
    h = round((hi_v - lo_v) * pixels_per_m)
    mask = np.uint8(cv2.resize(original, (w, h), interpolation=cv2.INTER_NEAREST) > 127)
    mask = np.pad(mask, 2)
    inner = cv2.distanceTransform(mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    outer = cv2.distanceTransform(1 - mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    signed = (inner - outer) / pixels_per_m

    def sample(u, v):
        x = (u - lo_u) * pixels_per_m + 2
        y = (hi_v - v) * pixels_per_m + 2
        return cv2.remap(signed, x.reshape(-1, x.shape[-1]), y.reshape(-1, y.shape[-1]),
                         interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                         borderValue=-.09).reshape(u.shape)
    return sample


def smooth_min(a, b, radius):
    overlap = np.maximum(radius - np.abs(a - b), 0)
    return np.minimum(a, b) - overlap * overlap / (4 * radius)


def volume(meta, size, field_path):
    ranges = [np.linspace(lo, hi, size, endpoint=False, dtype=np.float32) for lo, hi in zip(*BOUNDS)]
    z, y, x = np.meshgrid(ranges[2], ranges[1], ranges[0], indexing="ij")
    dom = meta["domains"]
    front = signed_mask("front-mask.png", dom["front"])(x, y)
    side = signed_mask("side-mask.png", dom["side"])(z, y)
    top = signed_mask("top-mask.png", dom["top"])(x, z)
    bottom = signed_mask("bottom-mask.png", dom["bottom"])(x, z)
    crown = signed_mask("top-contact.png", dom["top"])(x, z)
    sole = signed_mask("bottom-contact.png", dom["bottom"])(x, z)
    silhouette = smooth_min(front, side, .020)
    silhouette = np.minimum(silhouette, np.minimum(top, bottom))
    # The marked top cap and sole constrain the ends; the overall plan continues to constrain the whole form.
    silhouette = np.minimum(silhouette, crown + np.maximum(1.512 - y, 0) * 1.38)
    silhouette = np.minimum(silhouette, sole + np.maximum(y, 0) * 1.12)
    inside = silhouette > 0
    if inside.sum() < size ** 3 * .06:
        raise ValueError("Orthographic intersection does not contain a usable model")
    borders = (inside[:1], inside[-3:], inside[:, :1], inside[:, -3:], inside[:, :, :1], inside[:, :, -3:])
    if any(np.any(face) for face in borders):
        raise ValueError("Volume exceeds the sampling cage")
    silhouette.astype("<f4").tofile(field_path)
    return {"file": field_path.name, "resolution": size, "interiorSamples": int(inside.sum()),
            "sha256": digest(field_path)}


def main():
    orthographic = OUT / "orthographic.json"
    meta = json.loads(orthographic.read_text())
    if meta["state"] != "orthographic-inputs":
        raise ValueError("The four-view draft has been superseded by the corrected front elevation")
    for name, value in meta["masks"].items():
        if digest(OUT / "views" / name) != value:
            raise ValueError(f"Orthographic source changed: {name}")
    grids = {lod: volume(meta, size, OUT / f"volume-{lod}.bin") for lod, size in (("high", 76), ("low", 43))}
    result = {"graphic": meta["graphic"], "source": orthographic.name, "sourceSha256": digest(orthographic),
              "bounds": BOUNDS, "yawDeg": 90, "grids": grids,
              "method": "metric four-view silhouette intersection with separate crown and sole constraints",
              "maskHashes": meta["masks"]}
    (OUT / "volume.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(grids, indent=2))


if __name__ == "__main__":
    main()
