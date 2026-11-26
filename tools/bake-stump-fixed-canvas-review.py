"""Paint 0x0E57 in the source canvas without a landmark warp."""

import argparse
from importlib import import_module
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


review = import_module("bake-stump-contour-review")
LUMA = np.array([.50, .36, .14], np.float32)


def masked_blur(values, mask, sigma):
    return cv2.GaussianBlur(values*mask, (0, 0), sigma)/np.maximum(
        cv2.GaussianBlur(mask, (0, 0), sigma), 1e-5)


def bake(source, master):
    """Keep the original placement and use the donor for aligned texture."""
    h, w = source.shape[:2]
    density = 4
    size = (w*density, h*density)
    coords = review.registration.grids(w, h, density)
    rgb, coverage = review.registration.rgba_sample(source, coords)
    # Resample the full authored canvas at its original origin. No part is
    # translated, stretched to its own bounds, or sent through a geometric warp.
    paint = np.asarray(master.resize(size, Image.Resampling.LANCZOS), dtype=np.float32)
    pigment = paint[..., :3]
    valid = (paint[..., 3] >= 192).astype(np.float32) * (coverage > .97)
    valid = cv2.erode(valid, np.ones((3, 3), np.uint8))
    tonal = pigment @ LUMA
    fine = masked_blur(tonal, valid, .55) - masked_blur(tonal, valid, 2.6)
    grain = masked_blur(tonal, valid, 2.6) - masked_blur(tonal, valid, 5.5)
    strength = cv2.GaussianBlur(valid, (0, 0), .75)
    # Keep the source structure and add only local variation from the paint.
    # Limit the wider band to avoid substituting a shifted cut-face lip.
    delta = strength*(1.10*np.clip(fine, -37, 37) + .78*np.clip(grain, -17, 17))
    rgb += delta[..., None]*np.array([1.21, 1.01, .68], np.float32)
    alpha = np.rint(coverage*255).astype(np.uint8)
    pixels = np.dstack((np.clip(np.rint(rgb), 0, 255).astype(np.uint8), alpha))
    pixels[alpha == 0, :3] = 0
    source_opaque = coverage > .97
    return Image.fromarray(pixels), {
        "donor_interior_share": float((strength[source_opaque] >= .5).mean()),
        "fine_sigma": [.55, 2.6], "grain_sigma": [2.6, 5.5],
        "fine_gain": 1.10, "grain_gain": .78, "gain_rgb": [1.21, 1.01, .68]
    }


def main(args):
    source = review.rgba(args.source)
    original = Image.fromarray(source)
    prior = Image.open(args.prior).convert("RGBA")
    master = Image.open(args.output/"fixed-canvas-master.png").convert("RGBA")
    aspect_ratio = master.width * original.height / (master.height * original.width)
    if abs(aspect_ratio - 1) > .01:
        raise ValueError("The painted canvas aspect ratio drifted from the source")
    result, settings = bake(source, master)
    metrics = review.compare(original, prior, result, args.output,
                             ("Original MUL", args.prior_label, "Fixed canvas HD"))
    if any(metrics[key]["silhouette_xor"] for key in ("current", "candidate")):
        raise ValueError("Expected both HD samples to match the source alpha mask")
    result.save(args.output/"0E57.png")
    (args.output/"fixed-canvas.json").write_text(json.dumps({
        "graphic": "0x0E57", "logical_size": list(original.size), "texture_size": list(result.size),
        "master_canvas_size": list(master.size), "density": 4, "offset": [-1, -16],
        "texture_parameters": settings, "metrics_at_alpha_128": metrics, "runtime_imported": False,
    }, indent=2)+"\n")
    print(metrics, settings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("prior", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--prior-label", default="Landmark warp HD")
    main(parser.parse_args())
