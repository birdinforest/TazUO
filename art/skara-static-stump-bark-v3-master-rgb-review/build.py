"""Build the offline 0x0E57 mother-image RGB comparison."""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


OUT = Path(__file__).resolve().parent
REPO = OUT.parents[1]
SOURCE = REPO.parent / "UO-Memento/art/skara-resource-catalog/png/static-0E57.png"
V3 = OUT.parent / "skara-static-stump-bark-v3-review"


def components(mask):
    count, labels, stats, centers = cv2.connectedComponentsWithStats(mask.astype("uint8"))
    body = 1 + stats[1:, cv2.CC_STAT_AREA].argmax()
    return labels, stats, centers, body, set(range(1, count)) - {body}


def nearest_color(rgb, reliable, target):
    # Extend only from this component so adjacent roots and chips cannot bleed in.
    filled = rgb.copy()
    if np.any(target & ~reliable):
        _, nearest = cv2.distanceTransformWithLabels(
            (~reliable).astype("uint8"), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
        )
        palette = np.zeros((nearest.max() + 1, 3), dtype="uint8")
        palette[nearest[reliable]] = rgb[reliable]
        fill = target & ~reliable
        filled[fill] = palette[nearest[fill]]
    return filled


def comparison(images, background, output):
    width, height = images[0][1].size
    cell = width + 30
    sheet = Image.new("RGBA", (cell * len(images), height + 126), background)
    draw = ImageDraw.Draw(sheet)
    for col, (title, image) in enumerate(images):
        x = col * cell + 15
        draw.text((x, 9), title, fill="#9b7657" if background == "#26231e" else "#41372e")
        sheet.alpha_composite(image, (x, 29))
        draw.text((x, height + 41), "Game size (47 x 60)", fill="#9b7657" if background == "#26231e" else "#41372e")
        sheet.alpha_composite(image.resize((47, 60), Image.Resampling.BOX), (x, height + 59))
    sheet.convert("RGB").save(output)


def main():
    original = Image.open(SOURCE).convert("RGBA")
    shipped = Image.open(V3 / "0E57.png").convert("RGBA")
    size = (4 * original.width, 4 * original.height)
    assert shipped.size == size
    raw = Image.open(V3 / "fixed-canvas-master.png").convert("RGBA")
    master = raw.resize(size, Image.Resampling.LANCZOS)
    paint = np.asarray(master)
    alpha = np.asarray(shipped.getchannel("A"))
    src_labels, _, src_centers, src_body, src_chips = components(alpha >= 128)
    paint_labels, paint_stats, paint_centers, paint_body, paint_chips = components(paint[..., 3] >= 128)
    assert len(src_chips) == len(paint_chips) == 9
    _, nearest = cv2.distanceTransformWithLabels(
        (src_labels == 0).astype("uint8"), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
    )
    labels_by_seed = np.zeros(nearest.max() + 1, dtype=src_labels.dtype)
    opaque = src_labels > 0
    labels_by_seed[nearest[opaque]] = src_labels[opaque]
    src_labels = np.where(alpha > 0, labels_by_seed[nearest], 0)

    body = src_labels == src_body
    reliable_body = (paint_labels == paint_body) & (paint[..., 3] >= 224)
    rgb = np.zeros((*alpha.shape, 3), dtype="uint8")
    rgb[body] = nearest_color(paint[..., :3], reliable_body, body)[body]
    chip_adjustments = []
    for chip in sorted(src_chips):
        donor = min(paint_chips, key=lambda part: np.linalg.norm(paint_centers[part] - src_centers[chip]))
        paint_chips.remove(donor)
        x, y, w, h = cv2.boundingRect((src_labels == chip).astype("uint8"))
        px, py, pw, ph, _ = paint_stats[donor]
        chip_rgba = paint[py : py + ph, px : px + pw].copy()
        own_chip = paint_labels[py : py + ph, px : px + pw] == donor
        chip_rgba[~own_chip] = 0
        resized = np.asarray(Image.fromarray(chip_rgba).resize((w, h), Image.Resampling.LANCZOS))
        target = src_labels[y : y + h, x : x + w] == chip
        valid = resized[..., 3] >= 192
        assert np.any(valid)
        patch = nearest_color(resized[..., :3], valid, target)
        rgb[y : y + h, x : x + w][target] = patch[target]
        chip_adjustments.append({
            "master_box": [int(v) for v in (px, py, pw, ph)],
            "source_box": [int(v) for v in (x, y, w, h)],
            "extended_pixels": int(np.count_nonzero(target & ~valid)),
        })

    candidate = Image.fromarray(np.dstack((rgb, alpha)))
    candidate.save(OUT / "0E57.png")
    original_mask = np.asarray(original.getchannel("A")) >= 128
    visible = np.asarray(candidate.resize(original.size, Image.Resampling.BOX).getchannel("A")) >= 128
    assert np.array_equal(original_mask, visible)
    changed = body & ~reliable_body
    assert np.array_equal(np.asarray(candidate)[body & reliable_body, :3], paint[body & reliable_body, :3])
    images = [
        ("Original", original.resize(size, Image.Resampling.NEAREST)),
        ("Current v3", shipped),
        ("Master resized to 4x", master),
        ("Master RGB + source mask", candidate),
    ]
    comparison(images, "#ddd7c9", OUT / "comparison-light.png")
    comparison(images, "#26231e", OUT / "comparison-dark.png")
    metrics = {
        "graphic": "0x0E57",
        "asset_version": "0E57-bark-v3-master-rgb-review",
        "method": "master-rgb-local-edge-repair-v1",
        "master_size": raw.size,
        "texture_size": size,
        "original_draw_offset": [-1, -16],
        "body_rgb_copied_pixels": int(np.count_nonzero(body & reliable_body)),
        "body_rgb_extended_pixels": int(np.count_nonzero(changed)),
        "chip_adjustments": chip_adjustments,
        "alpha_equals_current_v3": True,
        "logical_silhouette_xor": 0,
        "visible_components": 1 + len(src_chips),
        "new_image_generation_calls": 0,
        "runtime_imported": False,
    }
    (OUT / "review.json").write_text(json.dumps(metrics, indent=2) + "\n")


if __name__ == "__main__":
    main()
