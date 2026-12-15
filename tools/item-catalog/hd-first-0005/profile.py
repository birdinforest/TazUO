#!/usr/bin/env python3
"""Derive Three.js profiles and packed PBR maps from the completed 0005 HD sprite."""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "art/item/0005-hd-first-v1"


def nearest_fill(values, visible):
    _, labels = cv2.distanceTransformWithLabels(np.uint8(~visible), cv2.DIST_L2, 5,
                                                labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros((labels.max() + 1, *values.shape[2:]), dtype=values.dtype)
    lut[labels[visible]] = values[visible]
    return lut[labels]


def read(out, prefix):
    return np.array(Image.open(out / "hd" / f"0005-{prefix}.png"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    out = args.output
    info = json.loads((out / "generation.json").read_text())
    for filename, checksum in info["outputs"].items():
        if sha(out / "hd" / filename) != checksum:
            raise ValueError(f"{filename} differs from the checked HD rendition")
    albedo = read(out, "albedo")
    faces = read(out, "faces")
    visible = albedo[..., 3] > 0
    inside = faces == 85
    if np.any(inside & ~visible):
        raise ValueError("Front face includes pixels outside the HD alpha")
    contours, hierarchy = cv2.findContours(np.uint8(inside) * 255, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if not len(contours):
        raise ValueError("HD front face is empty")
    outer = [i for i, item in enumerate(hierarchy[0]) if item[3] == -1 and cv2.contourArea(contours[i]) > 1]
    if len(outer) != 1:
        raise ValueError("Expected one connected front face")
    selected = outer[0]
    x0, y0, width, height = cv2.boundingRect(contours[selected])

    def simplify(contour, epsilon):
        points = cv2.approxPolyDP(contour, epsilon, True)[:, 0, :].astype(float)
        # Straighten only the actual mating plane; the rest of the profile is the sampled raster contour.
        points[np.abs(points[:, 0] - x0) <= 1, 0] = x0
        return points.tolist()

    atlases = out / "model-textures"
    atlases.mkdir(parents=True, exist_ok=True)
    padded_albedo = nearest_fill(albedo[..., :3], visible)
    padded_normal = nearest_fill(read(out, "normal"), visible)
    metalness = np.where(read(out, "material-mask") > 0, 177, 0).astype(np.uint8)
    packed = nearest_fill(np.stack([read(out, "ao"), read(out, "roughness"), metalness], axis=-1), visible)
    for name, image in [("albedo", padded_albedo), ("normal", padded_normal), ("orm", packed)]:
        Image.fromarray(image).save(atlases / f"0005-{name}.png")
        if name == "albedo" and not np.array_equal(image[visible], albedo[..., :3][visible]):
            raise ValueError("Model base color did not retain the delivered HD pixels")
    profiles = {
        lod: {"outer": simplify(contours[selected], error),
              "holes": [simplify(contour, error) for i, contour in enumerate(contours)
                        if hierarchy[0, i, 3] == selected and cv2.contourArea(contour) > 1]}
        for lod, error in [("high", .85), ("low", 2.25)]
    }
    if len(profiles["high"]["outer"]) <= len(profiles["low"]["outer"]):
        raise ValueError("Lower profile did not simplify the HD edge")
    result = {
        "graphic": "0005", "stage": "derived-from-hd", "sourceGeneration": sha(out / "generation.json"),
        "textureSize": list(albedo.shape[:2][::-1]),
        "frontBounds": {"left": x0, "top": y0, "width": width, "height": height},
        "dimensionsM": {"width": .52, "height": 1.512, "depth": .219},
        "placement": {"yawDeg": 90, "floorM": 0, "localJoinX": 0},
        "sideSamplingOffsetPx": [-8, 4],
        "profiles": profiles,
        "hdInputHashes": info["outputs"],
        "textureHashes": {path.name: sha(path) for path in sorted(atlases.glob("*.png"))},
        "stableAssumptions": ["single-view thickness and reverse face", "grid height = 12 x 0.126 m",
                              "material-mask separates copper from stone for PBR metalness"],
    }
    (out / "profile.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"HD contour -> {len(profiles['high']['outer'])} high / {len(profiles['low']['outer'])} low vertices")
    print(f"Retained RGB at {np.count_nonzero(visible)} covered atlas pixels")


if __name__ == "__main__":
    main()
