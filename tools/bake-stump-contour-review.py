"""Register the painted 0x0E57 stump to the original sprite coverage."""

import argparse
from importlib import import_module
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw


sys.path.insert(0, str(Path(__file__).parent / "human-animation"))
registration = import_module("bake-dragon-walk-review")

# Logical source pixel centers and corresponding painted master pixels.
LANDMARKS = (
    ("cut back", (23, 1), (547, 37)),
    ("cut left", (14.5, 7), (325, 155)),
    ("cut right", (33.5, 8), (774, 172)),
    ("ring center", (22, 7), (601, 174)),
    ("cut front left", (17, 11.5), (392, 250)),
    ("cut front right", (32, 11.7), (730, 264)),
    ("cut front center", (26, 13.2), (607, 305)),
    ("trunk left seam", (16, 17), (334, 432)),
    ("trunk right seam", (34.7, 18), (777, 423)),
    ("left root tip", (9.3, 23.7), (201, 578)),
    ("left root hollow", (15.8, 25), (332, 593)),
    ("right root tip", (41.8, 24), (976, 595)),
    ("right root hollow", (36.4, 25.4), (817, 624)),
    ("front root shoulder", (20.5, 22.6), (466, 492)),
    ("front root center", (24.3, 28.9), (523, 699)),
    ("main root tip", (29.1, 37), (663, 880)),
    ("lower left root tip", (14.1, 31), (298, 723)),
    ("lower right root tip", (37.7, 32), (885, 779)),
    ("lower right root gap", (33.1, 32.2), (726, 750)),
)
CHIP_MAP = {2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 8, 8: 7, 9: 9, 10: 10}


def rgba(path):
    with Image.open(path) as image:
        return np.array(image.convert("RGBA"))


def components(image):
    count, labels, stats, _ = cv2.connectedComponentsWithStats((image[..., 3] >= 192).astype(np.uint8))
    if count != 11 or not np.argmax(stats[1:, cv2.CC_STAT_AREA]) == 0:
        raise ValueError("Expected one main stump and nine separate chips")
    return labels, stats


def extended_colors(image, component):
    core = cv2.erode(component.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    _, nearest = cv2.distanceTransformWithLabels((~core).astype(np.uint8), cv2.DIST_L2, 5,
                                                 labelType=cv2.DIST_LABEL_PIXEL)
    return np.vstack(([[0, 0, 0]], image[core, :3]))[nearest].astype(np.float32)


def bake(source, master):
    source_labels, source_stats = components(source)
    master_labels, master_stats = components(master)
    h, w = source.shape[:2]
    coords = registration.grids(w, h, 4)
    rgb, alpha = registration.rgba_sample(source, coords)
    # Extend each source component through antialiasing pixels independently.
    _, nearest = cv2.distanceTransformWithLabels((source_labels == 0).astype(np.uint8),
                                                cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    owner = np.r_[0, source_labels[source_labels > 0]][nearest].astype(np.float32)
    owner = registration.remap(owner, coords, cv2.INTER_NEAREST, cv2.BORDER_REPLICATE)
    result = rgb.copy()
    # Normalize target coordinates to logical pixels before fitting the TPS.
    _, points, paint_points = zip(*LANDMARKS)
    lookup = registration.thin_plate_map(points, paint_points, coords)
    for part, painted in {1: 1, **CHIP_MAP}.items():
        sx, sy, sw, sh, _ = source_stats[part]
        tx, ty, tw, th, _ = master_stats[painted]
        if part == 1:
            uv = lookup
        else:
            uv = (coords - [sx, sy] + .5)*[tw/sw, th/sh] + [tx-.5, ty-.5]
        uv = (uv - [tx, ty]).astype(np.float32)
        cell = master[ty:ty+th, tx:tx+tw]
        mask = master_labels[ty:ty+th, tx:tx+tw] == painted
        colors = extended_colors(cell, mask)
        paint = registration.remap(colors, uv, border=cv2.BORDER_REPLICATE)
        support = registration.remap(mask.astype(np.float32), uv)
        # Keep source-scale light and dark masses while carrying the full
        # painted texture into the interior. Where the donor misses the
        # source silhouette, keep more of the existing body shading.
        amount = (0.61 + 0.27*support)[..., None]
        if part != 1:
            amount = (0.73 + 0.17*support)[..., None]
        selection = (owner == part) & (alpha > 0)
        result[selection] = (rgb*(1-amount) + paint*amount)[selection]
    # Preserve the source's area decisions while keeping a clean edge at 4x.
    sharpened = np.clip((alpha-.5)*1.5+.5, 0, 1)
    reduced = sharpened.reshape(h, 4, w, 4).mean((1, 3)) >= .5
    changed = reduced != (source[..., 3] >= 128)
    restore = changed.repeat(4, axis=0).repeat(4, axis=1)
    sharpened[restore] = alpha[restore]
    a = np.rint(sharpened*255).astype(np.uint8)
    pixels = np.dstack((np.rint(np.clip(result, 0, 255)).astype(np.uint8), a))
    pixels[a == 0, :3] = 0
    return Image.fromarray(pixels)


def logical_mask(image, source_size):
    return np.asarray(image.resize(source_size, Image.Resampling.BOX).getchannel("A")) >= 128


def compare(source, current, candidate, output,
            labels=("Original MUL", "Current HD", "Outline-registered HD")):
    size = source.size
    w, h = size
    for mode, bg, text in (("light", "#dfdbd0", "#272524"), ("dark", "#292f35", "#f2ecdf")):
        sheet = Image.new("RGBA", (3*(4*w+30), 5*h+66), bg)
        draw = ImageDraw.Draw(sheet)
        for column, (sprite, label) in enumerate(zip((source, current, candidate), labels, strict=True)):
            x = 15 + column*(4*w+30)
            draw.text((x, 11), label, fill=text)
            large = sprite.resize((w*4, h*4), Image.Resampling.NEAREST)
            sheet.alpha_composite(large, (x, 29))
            draw.text((x, h*4+38), "Game size", fill=text)
            sheet.alpha_composite(sprite.resize(size, Image.Resampling.BOX), (x, h*4+56))
        sheet.convert("RGB").save(output / f"comparison-{mode}.png")
    mask = logical_mask(source, size)
    stats = {}
    for name, image in (("current", current), ("candidate", candidate)):
        other = logical_mask(image, size)
        stats[name] = {"silhouette_xor": int((mask ^ other).sum()),
                       "silhouette_iou": float((mask & other).sum()/(mask | other).sum())}
    return stats


def main(args):
    source = rgba(args.source)
    master = rgba(args.output / "painted-master.png")
    generated = bake(source, master)
    source_image = Image.fromarray(source)
    current = Image.fromarray(rgba(args.current))
    metrics = compare(source_image, current, generated, args.output)
    if metrics["candidate"]["silhouette_xor"]:
        raise ValueError("Logical silhouette changed")
    generated.save(args.output / "0E57.png")
    (args.output / "registration.json").write_text(json.dumps({
        "graphic": "0x0E57", "logical_size": list(source_image.size),
        "texture_size": list(generated.size), "density": 4,
        "offset": [22-source_image.width//2, 44-source_image.height],
        "source_to_master_landmarks": LANDMARKS,
        "chip_component_map": CHIP_MAP, "metrics_at_alpha_128": metrics,
        "runtime_imported": False,
    }, indent=2)+"\n")
    print(metrics)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("output", type=Path)
    main(parser.parse_args())
