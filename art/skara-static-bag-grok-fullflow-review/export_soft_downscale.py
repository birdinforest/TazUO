"""Shrink the bag master to the native canvas times four with blended pixels.

The master keeps its own proportions. It is scaled uniformly until it fits
inside 176x120. Edges come from a soft white matte, and the resize is one
Lanczos pass on premultiplied color, so partial pixels stay partial.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
MASTER = HERE / "grok-v1-master.jpg"
NATIVE = HERE / "static-0E76.png"
OUTPUT = HERE / "0E76-v6.png"
SHEET = HERE / "comparison-soft-downscale.png"


def soft_alpha(rgb):
    channels = rgb.astype(np.float32)
    darkness = 255.0 - channels.min(axis=2)
    chroma = channels.max(axis=2) - channels.min(axis=2)
    # Page white is bright and nearly grey. Cloth and rope carry chroma or shade.
    from_color = np.clip((chroma - 8.0) / 12.0, 0.0, 1.0)
    from_shade = np.clip((darkness - 6.0) / 22.0, 0.0, 1.0)
    return np.maximum(from_color, from_shade)


def content_box(alpha, threshold=0.04):
    ys, xs = np.where(alpha > threshold)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def premultiply(rgb, alpha):
    prem = np.zeros((*rgb.shape[:2], 4), dtype=np.float32)
    prem[..., :3] = rgb.astype(np.float32) * alpha[..., None]
    prem[..., 3] = alpha * 255.0
    return prem


def unpremultiply(prem):
    alpha = prem[..., 3]
    rgb = np.zeros_like(prem[..., :3])
    visible = alpha > 0.0
    rgb[visible] = prem[..., :3][visible] / (alpha[visible, None] / 255.0)
    out = np.zeros(prem.shape, dtype=np.uint8)
    out[..., :3] = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(np.rint(alpha), 0, 255).astype(np.uint8)
    out[out[..., 3] == 0, :3] = 0
    return out


def main():
    native = Image.open(NATIVE)
    target = (native.width * 4, native.height * 4)
    rgb = np.asarray(Image.open(MASTER).convert("RGB"))
    alpha = soft_alpha(rgb)
    x0, y0, x1, y1 = content_box(alpha)
    pad = 8
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    crop_rgb = rgb[y0:y1, x0:x1]
    crop_alpha = alpha[y0:y1, x0:x1]
    crop_h, crop_w = crop_alpha.shape
    scale = min(target[0] / crop_w, target[1] / crop_h)
    resized_size = (max(1, round(crop_w * scale)), max(1, round(crop_h * scale)))
    prem = premultiply(crop_rgb, crop_alpha)
    resized = np.asarray(
        Image.fromarray(np.clip(np.rint(prem), 0, 255).astype(np.uint8), mode="RGBA").resize(
            resized_size, Image.Resampling.LANCZOS
        ),
        dtype=np.float32,
    )
    sprite = unpremultiply(resized)
    canvas = np.zeros((target[1], target[0], 4), dtype=np.uint8)
    ox = (target[0] - sprite.shape[1]) // 2
    oy = (target[1] - sprite.shape[0]) // 2
    canvas[oy:oy + sprite.shape[0], ox:ox + sprite.shape[1]] = sprite
    Image.fromarray(canvas).save(OUTPUT)

    levels = np.unique(canvas[..., 3])
    partial = (canvas[..., 3] > 0) & (canvas[..., 3] < 255)
    record = {
        "output": str(OUTPUT),
        "target_size": list(target),
        "sprite_size": [int(sprite.shape[1]), int(sprite.shape[0])],
        "uniform_scale": round(float(scale), 4),
        "alpha_levels": int(levels.size),
        "partial_pixels": int(partial.sum()),
        "transparent_rgb_nonzero": int(((canvas[..., 3] == 0) & canvas[..., :3].any(2)).sum()),
    }
    (HERE / "soft-downscale.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record))

    image = Image.fromarray(canvas)
    sheet = Image.new("RGBA", (target[0] * 2 + 36, target[1] + 36), "#ddd7c9")
    dark_panel = Image.new("RGBA", target, "#2a241e")
    dark_panel.alpha_composite(image)
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 8), "Light", fill="#41372e")
    draw.text((target[0] + 24, 8), "Dark", fill="#41372e")
    sheet.alpha_composite(image, (12, 28))
    sheet.alpha_composite(dark_panel, (target[0] + 24, 28))
    sheet.convert("RGB").save(SHEET)


if __name__ == "__main__":
    main()
