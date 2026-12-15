#!/usr/bin/env python3
"""Author the original 2D master and aligned Skara HD channels for the 0005 study."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUTPUT = ROOT / "art/item/0005-hd-first-v1"
GRAPHIC = "0005"
LOGICAL = (44, 89)
FACTOR = 4
MASTER = 16


def binned(mask):
    box = Image.fromarray(mask.astype(np.uint8) * 255).getbbox()
    return list(box) if box else None


def source_sprite(root):
    path = ROOT / "tools/house-3d/extract-map-building.py"
    spec = importlib.util.spec_from_file_location("source_art", path)
    loader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loader)
    with (root / "artidx.mul").open("rb") as index, (root / "art.mul").open("rb") as art:
        source = loader.image_for(index, art, int(GRAPHIC, 16), 0, b"", False)
    if source.size != LOGICAL:
        raise ValueError("Unexpected source canvas for 0x0005")
    return source


def polygon(points, scale, shift=(0, 0)):
    image = Image.new("L", tuple(v * scale for v in LOGICAL))
    ImageDraw.Draw(image).polygon([((x + shift[0]) * scale, (y + shift[1]) * scale) for x, y in points], fill=255)
    return np.asarray(image) != 0


def grain(x, y):
    rng = np.random.default_rng(1405)
    result = np.zeros_like(x, dtype=np.float32)
    for period, power in [(8.0, .75), (3.3, .39), (1.0, .19), (.38, .1)]:
        for _ in range(6):
            a, b, phase = rng.uniform(-1, 1, 3)
            result += np.cos((a * x + b * y) * (2 * np.pi / period) + phase * np.pi) * power / 2.45
    return result


def paint():
    # Original faceted silhouette, painted directly in logical 2D coordinates.
    face_outline = [(5, 2), (10, 2), (16, 6), (19.4, 12), (20.5, 19), (19, 25),
                    (16, 31), (12.5, 36.5), (11.5, 41.5), (17, 42.5), (22.8, 48.8),
                    (21.8, 53.8), (15, 51.1), (11, 47.6), (10.4, 67.1),
                    (8, 72), (5, 72), (5, 36), (8.5, 32), (11.1, 27), (13.5, 21),
                    (13, 16.4), (9.5, 12), (5, 11)]
    face = polygon(face_outline, MASTER)
    side = polygon(face_outline, MASTER, (-4.5, 1.6)) & ~face
    shadow = (face | side)
    # Hand-authored decorative bands and the inlaid shape are clipped to the painted face.
    copper = (
        polygon([(4.8, 39.2), (12.8, 40.5), (13.1, 43.2), (4.8, 41.8)], MASTER)
        | polygon([(4.8, 64.8), (10.8, 64), (10.7, 66), (4.8, 67.4)], MASTER)
        | polygon([(16, 44.3), (19.5, 46.2), (18.5, 47.8), (15.7, 45.4)], MASTER)
    ) & face
    height_px, width_px = face.shape
    y, x = np.meshgrid(np.arange(height_px) / MASTER, np.arange(width_px) / MASTER, indexing="ij")
    texture = grain(x, y)
    edge = cv2.distanceTransform(face.astype(np.uint8), cv2.DIST_L2, 3) / MASTER
    side_edge = cv2.distanceTransform(side.astype(np.uint8), cv2.DIST_L2, 3) / MASTER
    rim = np.clip(1 - np.abs(edge - .62) / .68, 0, 1)
    chisel = (.5 + .5 * np.sin(.69 * y + .82 * x)) * np.clip(1 - edge / 2.1, 0, 1)
    streak = np.sin(x * 5.1 + y * .25 + np.sin(y * .15)) * .012
    light = .83 + .12 * texture + .14 * rim - .035 * chisel + streak
    side_light = .70 + .10 * texture + .09 * np.clip(side_edge / 2.4, 0, 1)
    stone_rgb = np.array([146, 135, 114]) * light[..., None]
    flank_rgb = np.array([86, 92, 86]) * side_light[..., None]
    patina = np.clip(texture * .18 + .045, 0, .24)
    metal_rgb = (np.array([186, 136, 68]) * (1 - patina[..., None])
                 + np.array([94, 132, 105]) * patina[..., None]) * (1 + texture[..., None] * .11)
    rgb = np.zeros((*face.shape, 3), np.uint8)
    for mask, colors in [(face, stone_rgb), (side, flank_rgb), (copper, metal_rgb)]:
        rgb[mask] = np.uint8(np.clip(colors[mask] + .5, 0, 255))
    alpha = np.uint8(shadow) * 255
    master = Image.fromarray(np.dstack((rgb, alpha)))
    relief = texture * .17 + streak * 2.8 + chisel * .035 + copper * .075
    rough = np.where(copper, .60 + texture * .05, .83 + texture * .05)
    ao = np.clip(.97 - .09 * np.maximum(-texture, 0) - .06 * chisel, .77, 1)
    return master, face, copper, relief, rough, ao


def nearest_label(mask):
    size = tuple(v * FACTOR for v in LOGICAL)
    return np.asarray(Image.fromarray(np.uint8(mask) * 255).resize(size, Image.Resampling.NEAREST)) > 0


def reduce_data(values):
    width, height = [v * FACTOR for v in LOGICAL]
    return cv2.resize(values.astype(np.float32), (width, height), interpolation=cv2.INTER_AREA)


def write_color(master):
    alpha = np.asarray(master, dtype=np.uint16)[..., 3]
    color = np.asarray(master, dtype=np.uint16)[..., :3]
    premult = ((color * alpha[..., None] + 127) // 255).astype(np.uint8)
    size = tuple(v * FACTOR for v in LOGICAL)
    data = np.array(Image.fromarray(np.dstack((premult, alpha.astype(np.uint8)))).resize(size, Image.Resampling.LANCZOS))
    valid = data[..., 3] >= 128
    rgb = np.zeros_like(data[..., :3])
    rgb[valid] = np.uint8(np.clip(np.rint(data[..., :3][valid] * 255.0 / data[..., 3][valid, None]), 0, 255))
    return np.dstack((rgb, np.uint8(valid) * 255)), valid


def save_compare(source, master, product, output):
    for level, size in [(1, LOGICAL), (4, (176, 356))]:
        panels = [source.resize(size, Image.Resampling.NEAREST),
                  master.resize(size, Image.Resampling.LANCZOS), product.resize(size, Image.Resampling.BOX)]
        for label, fill, color in [("light", "#e3ded1", "#302b21"), ("dark", "#363b36", "#f1eee5")]:
            gap = 18
            board = Image.new("RGB", (3 * (size[0] + gap) + gap, size[1] + 43), fill)
            draw = ImageDraw.Draw(board)
            font = ImageFont.load_default(size=10 if level == 1 else 15)
            for index, (image, title) in enumerate(zip(panels, ("Source", "Master", "HD candidate"))):
                x = gap + index * (size[0] + gap)
                draw.text((x, 8), title, fill=color, font=font)
                board.paste(image, (x, 29), image)
            board.save(output / f"comparison-{level}x-{label}.png")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    out = args.output
    hd = out / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    source = source_sprite(args.data)
    source.save(out / "source-reference.png")
    master, face, copper, relief, rough, ao = paint()
    master.save(out / "master.png")
    rgba, visible = write_color(master)
    product = Image.fromarray(rgba)
    product.save(hd / "0005-albedo.png")
    front = nearest_label(face) & visible
    islands, labels, stats, _ = cv2.connectedComponentsWithStats(front.astype(np.uint8))
    if islands < 2:
        raise ValueError("Painted front mask has no foreground")
    front = labels == (np.argmax(stats[1:, cv2.CC_STAT_AREA]) + 1)
    face_map = np.where(front, 85, np.where(visible, 170, 0)).astype(np.uint8)
    front_profile = face_map == 85
    material = nearest_label(copper) & front_profile
    reduced_relief = reduce_data(relief)
    dy, dx = np.gradient(reduced_relief)
    normal = np.stack((-dx * 1.7, dy * 1.7, np.ones_like(dx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1)[..., None]
    normals = np.uint8(np.rint((normal + 1) * 127.5))
    normals[~visible] = (128, 128, 255)
    roughness = np.uint8(np.clip(reduce_data(rough) * 255 + .5, 0, 255))
    occlusion = np.uint8(np.clip(reduce_data(ao) * 255 + .5, 0, 255))
    roughness[~visible], occlusion[~visible] = 212, 255
    for name, data in [("normal", normals), ("roughness", roughness), ("faces", face_map), ("ao", occlusion),
                       ("material-mask", np.uint8(material) * 255)]:
        Image.fromarray(data).save(hd / f"0005-{name}.png")
    if np.any(rgba[~visible, :3]) or set(np.unique(face_map)) != {0, 85, 170}:
        raise ValueError("Coverage, transparent RGB or face classes do not meet offline checks")
    count, _ = cv2.connectedComponents(front_profile.astype(np.uint8))
    if count != 2:
        raise ValueError("Authored front face is disconnected")
    save_compare(source, master, product, out)
    source_mask = np.asarray(source)[..., 3] >= 128
    candidate_mask = np.asarray(product.resize(LOGICAL, Image.Resampling.BOX))[..., 3] >= 128
    union = np.count_nonzero(source_mask | candidate_mask)
    metrics = {"sourceBBox": binned(source_mask), "candidateBBox": binned(candidate_mask),
               "logicalSilhouetteIoU": float(np.count_nonzero(source_mask & candidate_mask) / union),
               "differentLogicalPixels": int(np.count_nonzero(source_mask ^ candidate_mask)),
               "facePixelCounts": {str(k): int((face_map == k).sum()) for k in (85, 170)},
               "frontBBoxHd": binned(front_profile)}
    metadata = {
        "graphic": GRAPHIC, "version": "hd-first-v1", "method": "authored-2d-master-v1",
        "status": "offline-candidate", "priorModel": "../models/item/0005/0005-next-100-v1-threejs-high-new.glb",
        "source": {"art": "art.mul", "index": "artidx.mul", "graphicIndex": 0x4005,
                   "canvas": LOGICAL, "logicalWorldAnchorPx": [22, 67], "drawOffsetPx": [0, -45], "mapHeightZ": 12},
        "master": {"canvas": master.size, "source": "paint.py", "rasterizer": "Pillow and authored 2D masks",
                   "toolCalls": 1, "externalGeneration": False, "background": "transparent"},
        "export": {"size": product.size, "scale": FACTOR, "sampling": "one Lanczos reduction, premultiplied RGBA",
                   "alpha": "authored coverage threshold 128", "faces": {"0": "outside", "85": "painted front", "170": "painted flank"}},
        "metrics": metrics, "comparisons": [path.name for path in sorted(out.glob("comparison-*.png"))],
        "acceptance": {"offlineFiles": "pass", "exactOriginalSilhouette": False,
                       "hdRuntimeImport": "not attempted", "inGame": "not tested"},
        "inputs": {"art.mul": digest(args.data / "art.mul"), "artidx.mul": digest(args.data / "artidx.mul")},
        "outputs": {path.name: digest(path) for path in sorted(hd.glob("*.png"))},
    }
    (out / "generation.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(metrics, ensure_ascii=False))


if __name__ == "__main__":
    main()
