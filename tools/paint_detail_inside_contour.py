"""Paint a master inside the native contour at 16x, then area-average down to 4x.

The contour is the native sprite alpha. Detail is sampled from the master in one
uniform cover pass, so the drawing is not squeezed to a different aspect. The
16x result is reduced to the native size times four by averaging each 4x4 block.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PAINT_SCALE = 16
FINAL_SCALE = 4


def matte(rgb):
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    return ~((rgb.min(axis=2) >= 248) & (chroma <= 10))


def content_box(mask):
    ys, xs = np.where(mask)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    return x0, y0, x1 - x0, y1 - y0


def cover_master(master_rgb, box):
    foreground = matte(master_rgb)
    x0, y0, width, height = content_box(foreground)
    crop = master_rgb[y0:y0 + height, x0:x0 + width]
    crop_mask = foreground[y0:y0 + height, x0:x0 + width]
    box_w, box_h = box[2], box[3]
    scale = max(box_w / width, box_h / height)
    resized = Image.fromarray(np.dstack((crop, crop_mask.astype(np.uint8) * 255)))
    resized = resized.resize((max(1, round(width * scale)), max(1, round(height * scale))), Image.Resampling.LANCZOS)
    paste_x = box[0] + (box_w - resized.width) // 2
    paste_y = box[1] + (box_h - resized.height) // 2
    return np.asarray(resized), paste_x, paste_y, scale


def paint(native_path, master_path, output_path):
    native = Image.open(native_path).convert("RGBA")
    native_alpha = np.asarray(native.getchannel("A"))
    paint_size = (native.width * PAINT_SCALE, native.height * PAINT_SCALE)
    final_size = (native.width * FINAL_SCALE, native.height * FINAL_SCALE)
    mask = np.asarray(native.getchannel("A").resize(paint_size, Image.Resampling.NEAREST)) > 0
    master = np.asarray(Image.open(master_path).convert("RGB"))
    covered, paste_x, paste_y, scale = cover_master(master, content_box(mask))
    painted = np.zeros((*mask.shape, 4), dtype=np.uint8)
    src_h, src_w = covered.shape[:2]
    x0 = max(paste_x, 0)
    y0 = max(paste_y, 0)
    x1 = min(paste_x + src_w, mask.shape[1])
    y1 = min(paste_y + src_h, mask.shape[0])
    sx0, sy0 = x0 - paste_x, y0 - paste_y
    sample = covered[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
    region = mask[y0:y1, x0:x1]
    painted[y0:y1, x0:x1, :3][region] = sample[..., :3][region]
    painted[y0:y1, x0:x1, 3][region] = 255
    missing = mask & (painted[..., 3] == 0)
    if missing.any():
        import cv2
        _, nearest = cv2.distanceTransformWithLabels(
            (~(painted[..., 3] == 255)).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
        )
        known = painted[..., 3] == 255
        palette = np.zeros((int(nearest.max()) + 1, 3), dtype=np.uint8)
        palette[nearest[known]] = painted[..., :3][known]
        painted[missing, :3] = palette[nearest[missing]]
        painted[missing, 3] = 255

    # Average each 4x4 block. 16x native to 4x native is exactly four source pixels per side.
    block = PAINT_SCALE // FINAL_SCALE
    reduced = painted[..., :3].reshape(
        native.height * FINAL_SCALE, block, native.width * FINAL_SCALE, block, 3
    ).mean(axis=(1, 3))
    final_alpha = np.asarray(native.getchannel("A").resize(final_size, Image.Resampling.NEAREST))
    final = np.zeros((final_size[1], final_size[0], 4), dtype=np.uint8)
    visible = final_alpha > 0
    final[..., :3][visible] = np.clip(np.rint(reduced), 0, 255).astype(np.uint8)[visible]
    final[..., 3] = final_alpha
    Image.fromarray(final).save(output_path)
    return {
        "native_size": list(native.size),
        "final_size": list(final_size),
        "paint_size": list(paint_size),
        "uniform_cover_scale": round(float(scale), 4),
        "missing_pixels_filled": int(missing.sum()),
        "output": str(output_path),
    }


def comparison(native_path, previous_path, candidate_path, output_path):
    native = Image.open(native_path).convert("RGBA")
    previous = Image.open(previous_path).convert("RGBA")
    candidate = Image.open(candidate_path).convert("RGBA")
    size = candidate.size
    images = [
        ("Original", native.resize(size, Image.Resampling.NEAREST)),
        ("Previous HD", previous.resize(size, Image.Resampling.NEAREST) if previous.size != size else previous),
        ("Contour detail", candidate),
    ]
    cell = size[0] + 28
    sheet = Image.new("RGBA", (cell * 3, size[1] + 120), "#ddd7c9")
    draw = ImageDraw.Draw(sheet)
    for index, (title, image) in enumerate(images):
        x = index * cell + 14
        draw.text((x, 8), title, fill="#41372e")
        sheet.alpha_composite(image, (x, 28))
        draw.text((x, size[1] + 40), f"Game size ({native.width} x {native.height})", fill="#41372e")
        sheet.alpha_composite(image.resize(native.size, Image.Resampling.BOX), (x, size[1] + 62))
    sheet.convert("RGB").save(output_path)


def main():
    jobs = [
        (
            ROOT / "art/skara-static-harp-grok-fullflow-review/static-0EB2.png",
            ROOT / "art/skara-static-harp-grok-fullflow-review/grok-v1-master.jpg",
            ROOT / "art/skara-static-harp-grok-fullflow-review/0EB2-previous.png",
            ROOT / "art/skara-static-harp-grok-fullflow-review/0EB2-v4.png",
            ROOT / "art/skara-static-harp-grok-fullflow-review/comparison-contour.png",
        ),
        (
            ROOT / "art/skara-static-bag-grok-fullflow-review/static-0E76.png",
            ROOT / "art/skara-static-bag-grok-fullflow-review/grok-v1-master.jpg",
            ROOT / "art/skara-static-bag-grok-fullflow-review/0E76-previous.png",
            ROOT / "art/skara-static-bag-grok-fullflow-review/0E76-v5.png",
            ROOT / "art/skara-static-bag-grok-fullflow-review/comparison-contour.png",
        ),
    ]
    records = []
    for native, master, previous, output, sheet in jobs:
        record = paint(native, master, output)
        comparison(native, previous, output, sheet)
        records.append(record)
        print(json.dumps(record))


if __name__ == "__main__":
    main()
