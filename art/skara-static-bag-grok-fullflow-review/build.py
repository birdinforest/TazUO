"""Align the v3 pouch master onto the original 0x0E76 alpha and export comparisons."""
import json
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
from PIL import Image, ImageDraw
import sys

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "tools"))
from skara_sprite_alpha import resolve_alpha
SOURCE = OUT / "static-0E76.png"
MASTER = OUT / "grok-v3-master.jpg"
PREVIOUS = OUT / "0E76-previous.png"
CANVAS = (176, 120)
BOX = (60, 4, 56, 68)  # 4x of opaque bbox (15, 1, 14, 17)


def nearest_color(rgb, reliable, target):
    filled = rgb.copy()
    distances = np.zeros(target.shape, dtype=np.float32)
    if np.any(target & ~reliable):
        dist, nearest = cv2.distanceTransformWithLabels(
            (~reliable).astype("uint8"), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
        )
        palette = np.zeros((nearest.max() + 1, 3), dtype="uint8")
        palette[nearest[reliable]] = rgb[reliable]
        fill = target & ~reliable
        filled[fill] = palette[nearest[fill]]
        distances[fill] = dist[fill]
    return filled, distances


def matte(rgb):
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    neutral = (rgb.min(axis=2) >= 248) & (chroma <= 10)
    return ~neutral


def is_gold(rgb):
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (red > 160) & (green > 110) & (red > blue + 35) & (green > blue + 15)


def comparison(images, background, output, game_size):
    width, height = images[0][1].size
    cell = width + 36
    label = "#9b7657" if background == "#26231e" else "#41372e"
    sheet = Image.new("RGBA", (cell * len(images), height + 140), background)
    draw = ImageDraw.Draw(sheet)
    for col, (title, image) in enumerate(images):
        x = col * cell + 18
        draw.text((x, 8), title, fill=label)
        sheet.alpha_composite(image, (x, 28))
        draw.text((x, height + 40), f"Game size ({game_size[0]} x {game_size[1]})", fill=label)
        sheet.alpha_composite(image.resize(game_size, Image.Resampling.BOX), (x, height + 60))
    sheet.convert("RGB").save(output)


def main():
    start = perf_counter()
    original = Image.open(SOURCE).convert("RGBA")
    previous = Image.open(PREVIOUS).convert("RGBA")
    assert original.size == (44, 30)
    assert previous.size == CANVAS
    source = np.asarray(original)
    source_alpha = source[..., 3]
    # The installed albedo is already a 4x image with a feathered edge.
    alpha, alpha_info = resolve_alpha(np.asarray(previous.getchannel("A")), CANVAS)
    ys, xs = np.where(alpha > 0)
    BOX = (int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1))
    raw = np.asarray(Image.open(MASTER).convert("RGB"))
    foreground = matte(raw)
    ys, xs = np.where(foreground)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crop = raw[y0:y1, x0:x1]
    crop_mask = foreground[y0:y1, x0:x1]
    rgba = Image.fromarray(np.dstack((crop, crop_mask.astype(np.uint8) * 255)))
    resized = np.asarray(rgba.resize((BOX[2], BOX[3]), Image.Resampling.LANCZOS))
    sampled = np.zeros((*CANVAS[::-1], 3), dtype=np.uint8)
    sampled_alpha = np.zeros(CANVAS[::-1], dtype=np.uint8)
    sampled[BOX[1]:BOX[1] + BOX[3], BOX[0]:BOX[0] + BOX[2]] = resized[..., :3]
    sampled_alpha[BOX[1]:BOX[1] + BOX[3], BOX[0]:BOX[0] + BOX[2]] = resized[..., 3]

    target = alpha > 0
    source_gold = is_gold(source) & (source_alpha > 0)
    gold_target = np.asarray(
        Image.fromarray(source_gold.astype(np.uint8) * 255).resize(CANVAS, Image.Resampling.NEAREST)
    ) > 0
    master_gold = foreground & is_gold(raw)
    if not master_gold.any():
        raise SystemExit("master has no gold pixels")
    gold_colors = raw[master_gold].astype(np.float32)
    order = gold_colors.mean(axis=1).argsort()
    gold_shadow = np.median(gold_colors[order[: max(1, len(order) // 3)]], axis=0)
    gold_light = np.median(gold_colors[order[-(max(1, len(order) // 3)):]], axis=0)
    gy, gx = np.where(gold_target)
    center_y, center_x = gy.mean(), gx.mean()
    lit = (gy < center_y) & (gx <= center_x)
    sampled[gold_target] = gold_shadow.astype(np.uint8)
    sampled[gy[lit], gx[lit]] = gold_light.astype(np.uint8)

    reliable = (target & (sampled_alpha >= 248) & ~gold_target) | gold_target
    repaired, distances = nearest_color(sampled, reliable, target)
    extended = target & ~reliable
    rgb = np.zeros_like(repaired)
    rgb[target] = repaired[target]
    candidate = Image.fromarray(np.dstack((rgb, alpha)))
    candidate.save(OUT / "0E76-v4.png")

    logical = np.asarray(candidate.resize(original.size, Image.Resampling.BOX))
    silhouette_xor = int(np.count_nonzero((logical[..., 3] >= 128) != (source_alpha >= 128)))
    alpha_xor = int(np.count_nonzero(alpha != np.asarray(candidate.getchannel("A"))))
    invisible_colored = int(np.count_nonzero((alpha == 0) & (rgb.max(axis=2) > 0)))
    record = {
        "graphic": "0x0E76",
        "source_size": list(original.size),
        "target_size": list(CANVAS),
        "draw_offset": [0, 14],
        "opaque_bbox_logical": [15, 1, 14, 17],
        "master_file": MASTER.name,
        "master_size": [int(raw.shape[1]), int(raw.shape[0])],
        "master_format": "JPEG",
        "master_foreground_bbox": [int(x0), int(y0), int(x1 - x0), int(y1 - y0)],
        "resample": "one Lanczos pass from matted master bbox onto the soft-alpha bounds",
        "alpha": alpha_info,
        "alpha_matches_previous": bool(np.array_equal(alpha, np.asarray(previous.getchannel("A")))),
        "gold_landmark_pixels": int(gold_target.sum()),
        "gold_light_from_master": gold_light.astype(int).tolist(),
        "gold_shadow_from_master": gold_shadow.astype(int).tolist(),
        "extended_pixels": int(extended.sum()),
        "extended_distance_max": float(distances[extended].max()) if extended.any() else 0,
        "extended_distance_mean": float(distances[extended].mean()) if extended.any() else 0,
        "alpha_xor": alpha_xor,
        "logical_silhouette_xor": silhouette_xor,
        "invisible_colored_pixels": invisible_colored,
        "automatic_processing_seconds": round(perf_counter() - start, 3),
        "manual_paint_seconds": 0,
        "generations": 3,
        "selected_generation": "v4",
        "rejected": ["v1 open mouth and hanging rope", "v2 open mouth"],
        "runtime_imported": False,
    }
    (OUT / "verification.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record, indent=2))

    images = [
        ("Original", original.resize(CANVAS, Image.Resampling.NEAREST)),
        ("Previous HD", previous),
        ("Candidate soft alpha", candidate),
    ]
    comparison(images, "#ddd7c9", OUT / "comparison-light.png", original.size)
    comparison(images, "#26231e", OUT / "comparison-dark.png", original.size)
    Image.fromarray(np.dstack((crop, crop_mask.astype(np.uint8) * 255))).save(OUT / "grok-v3-matted.png")


if __name__ == "__main__":
    main()
