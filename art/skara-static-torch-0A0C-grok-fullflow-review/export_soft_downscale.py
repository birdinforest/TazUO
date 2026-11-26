"""Shrink the wall-torch master onto the native 44×44 canvas times four.

One premultiplied Lanczos pass. The painted torch is placed in the original
opaque box so the wall bar stays on the right of the tile. Normal, roughness,
faces and AO use that same pixel grid.
"""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
MASTER = HERE / "grok-v3-master.jpg"
NATIVE = HERE / "static-0A0C.png"
ALBEDO = HERE / "0A0C-v3.png"


def soft_alpha(rgb):
    channels = rgb.astype(np.float32)
    darkness = 255.0 - channels.min(axis=2)
    chroma = channels.max(axis=2) - channels.min(axis=2)
    from_color = np.clip((chroma - 8.0) / 12.0, 0.0, 1.0)
    from_shade = np.clip((darkness - 6.0) / 22.0, 0.0, 1.0)
    return np.maximum(from_color, from_shade)


def content_box(alpha, threshold=0.04):
    ys, xs = np.where(alpha > threshold)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def downscale():
    native = Image.open(NATIVE)
    target = (native.width * 4, native.height * 4)
    # Original opaque box, exclusive end, scaled by 4.
    box = tuple(v * 4 for v in native.getbbox())
    rgb = np.asarray(Image.open(MASTER).convert("RGB")).copy()
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    outside = (chroma <= 22) & (rgb.min(axis=2) > 90)
    count, labels = cv2.connectedComponents(outside.astype(np.uint8), connectivity=8)
    border = np.zeros(outside.shape, dtype=bool)
    border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    drop_ids = np.unique(labels[border & (labels > 0)])
    rgb[np.isin(labels, drop_ids)] = 255
    alpha = soft_alpha(rgb)
    x0, y0, x1, y1 = content_box(alpha)
    pad = 6
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    crop_rgb = rgb[y0:y1, x0:x1].astype(np.float32)
    crop_alpha = alpha[y0:y1, x0:x1]
    box_w, box_h = box[2] - box[0], box[3] - box[1]
    scale = min(box_w / crop_rgb.shape[1], box_h / crop_rgb.shape[0])
    resized_size = (max(1, round(crop_rgb.shape[1] * scale)), max(1, round(crop_rgb.shape[0] * scale)))
    prem = np.zeros((*crop_rgb.shape[:2], 4), dtype=np.float32)
    prem[..., :3] = crop_rgb * crop_alpha[..., None]
    prem[..., 3] = crop_alpha * 255.0
    resized = np.asarray(
        Image.fromarray(np.clip(np.rint(prem), 0, 255).astype(np.uint8), mode="RGBA").resize(
            resized_size, Image.Resampling.LANCZOS
        ),
        dtype=np.float32,
    )
    alpha_out = resized[..., 3]
    color = np.zeros_like(resized[..., :3])
    visible = alpha_out > 0
    color[visible] = resized[..., :3][visible] / (alpha_out[visible, None] / 255.0)
    sprite = np.zeros((*color.shape[:2], 4), dtype=np.uint8)
    sprite[..., :3] = np.clip(np.rint(color), 0, 255).astype(np.uint8)
    sprite[..., 3] = np.clip(np.rint(alpha_out), 0, 255).astype(np.uint8)
    sprite[sprite[..., 3] == 0, :3] = 0
    canvas = np.zeros((target[1], target[0], 4), dtype=np.uint8)
    ox = box[0] + (box_w - sprite.shape[1]) // 2
    oy = box[1] + (box_h - sprite.shape[0]) // 2
    canvas[oy:oy + sprite.shape[0], ox:ox + sprite.shape[1]] = sprite
    Image.fromarray(canvas).save(ALBEDO)
    return canvas, round(float(scale), 4)


def masked_blur(values, weight, radius):
    blurred_signal = cv2.GaussianBlur(values * weight, (0, 0), radius)
    blurred_weight = cv2.GaussianBlur(weight, (0, 0), radius)
    return blurred_signal / np.maximum(blurred_weight, 1e-4)


def surface_maps(albedo):
    rgb = albedo[..., :3].astype(np.float32)
    alpha = albedo[..., 3]
    coverage = alpha.astype(np.float32) / 255.0
    inside = alpha > 0
    luma = rgb[..., 0] * 0.30 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.11
    flame = inside & (rgb[..., 0] > 160) & (rgb[..., 0] > rgb[..., 2] + 35) & (rgb[..., 1] > 70)
    wood = inside & ~flame & (rgb[..., 0] > 80) & (rgb[..., 0] > rgb[..., 2] + 18) & (rgb[..., 1] > 45)
    iron = inside & ~flame & ~wood
    fine = masked_blur(luma, coverage, 1.1)
    base = masked_blur(luma, coverage, 4.5)
    relief = np.zeros_like(luma)
    relief[inside] = (fine - base)[inside]
    height = np.clip(relief / 42.0, -0.55, 0.55)

    def neighbor(axis, shift):
        sample = np.roll(height, shift, axis)
        valid = np.roll(inside, shift, axis)
        edge = [slice(None), slice(None)]
        edge[axis] = 0 if shift > 0 else -1
        valid[tuple(edge)] = False
        return np.where(valid, sample, height)

    dx = (neighbor(1, -1) - neighbor(1, 1)) * 0.9
    dy = (neighbor(0, -1) - neighbor(0, 1)) * 0.9
    normal = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    normal_png = np.full((*height.shape, 3), (128, 128, 255), dtype=np.uint8)
    normal_png[inside] = np.clip(np.rint((normal[inside] * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)

    recess = np.clip(-relief / 28.0, 0, 1)
    ao = np.full(height.shape, 255, dtype=np.uint8)
    ao_value = 1 - recess * 0.22
    ao_value[iron] = 1 - recess[iron] * 0.16
    ao_value[flame] = 1 - recess[flame] * 0.06
    ao[inside] = np.clip(np.rint(ao_value[inside] * 255), 0, 255).astype(np.uint8)

    rough = np.full(height.shape, 207, dtype=np.uint8)
    rough[wood] = np.rint(np.clip(207 + recess[wood] * 18, 190, 230)).astype(np.uint8)
    rough[iron] = np.rint(np.clip(118 - (luma[iron] - 90) * 0.12, 78, 150)).astype(np.uint8)
    rough[flame] = np.rint(np.clip(168 - recess[flame] * 8, 150, 190)).astype(np.uint8)

    faces = np.zeros(height.shape, dtype=np.uint8)
    faces[inside] = 85

    Image.fromarray(normal_png, mode="RGB").save(HERE / "0A0C-normal.png")
    Image.fromarray(rough, mode="L").save(HERE / "0A0C-roughness.png")
    Image.fromarray(ao, mode="L").save(HERE / "0A0C-ao.png")
    Image.fromarray(faces, mode="L").save(HERE / "0A0C-faces.png")
    return {
        "flame_pixels": int(flame.sum()),
        "wood_pixels": int(wood.sum()),
        "iron_pixels": int(iron.sum()),
        "normal_outside": [int(v) for v in normal_png[~inside][0]] if (~inside).any() else None,
        "roughness_wood_median": int(np.median(rough[wood])) if wood.any() else None,
        "roughness_iron_median": int(np.median(rough[iron])) if iron.any() else None,
        "roughness_flame_median": int(np.median(rough[flame])) if flame.any() else None,
        "ao_min_inside": int(ao[inside].min()) if inside.any() else None,
        "faces_values": [int(v) for v in np.unique(faces)],
    }


def comparison(albedo):
    native = Image.open(NATIVE).convert("RGBA")
    previous = Image.open(
        "/Users/forrrest/projects/TazUO/src/ClassicUO.Client/Data/WorldMaterials/SkaraHD/0A0C-albedo.png"
    ).convert("RGBA")
    candidate = Image.fromarray(albedo)
    size = candidate.size
    images = [
        ("Original", native.resize(size, Image.Resampling.NEAREST)),
        ("Previous HD", previous if previous.size == size else previous.resize(size, Image.Resampling.NEAREST)),
        ("Candidate", candidate),
    ]
    cell = size[0] + 24
    sheet = Image.new("RGBA", (cell * 3, size[1] + 28 + native.height + 24), "#ddd7c9")
    draw = ImageDraw.Draw(sheet)
    for index, (title, image) in enumerate(images):
        x = index * cell + 12
        draw.text((x, 6), title, fill="#41372e")
        sheet.alpha_composite(image, (x, 24))
        sheet.alpha_composite(image.resize(native.size, Image.Resampling.BOX), (x, size[1] + 36))
    sheet.convert("RGB").save(HERE / "comparison-v3.png")


def main():
    albedo, scale = downscale()
    maps = surface_maps(albedo)
    comparison(albedo)
    alpha = albedo[..., 3]
    record = {
        "albedo": str(ALBEDO),
        "size": [int(albedo.shape[1]), int(albedo.shape[0])],
        "uniform_scale": scale,
        "alpha_levels": int(np.unique(alpha).size),
        "partial_pixels": int(((alpha > 0) & (alpha < 255)).sum()),
        "transparent_rgb_nonzero": int(((alpha == 0) & albedo[..., :3].any(2)).sum()),
        "anchor": [0, 0],
        "materials_json": "unchanged; wall torch is not grass, water, stone, or a cobblestone name",
        **maps,
    }
    (HERE / "verification.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
