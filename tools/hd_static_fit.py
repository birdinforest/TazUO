"""Fit a painted master into a source static's 4× canvas and write review maps.

Drop the page, build a soft matte, then one premultiplied Lanczos. The soft rim
is then made fully opaque or fully transparent, and near-white pixels that
touch the outside are cleared. Cream and grey that sit inside the object stay.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import hd_static_queue as queue  # noqa: E402

CATALOG = Path("/Users/forrrest/projects/UO-Memento/art/skara-resource-catalog")
MATERIAL_ROUGHNESS = {
    "wood": 207,
    "metal": 118,
    "stone": 148,
    "foliage": 176,
    "plaster": 162,
    "thatch": 196,
    "slate": 136,
    "roof": 150,
    "water": 48,
    "grass": 170,
    "detail": 168,
}
ROUGHNESS = {
    "0459": 148, "045A": 148,
    "097D": 196, "098C": 214,
    "099F": 72, "09A0": 72,
    "09A8": 64,
    "09BB": 188,
    "09CB": 78,
    "09D7": 96, "09D8": 150, "09D9": 150, "09DB": 150,
    "09F1": 200, "09F2": 190,
    "0A12": 168, "0A13": 168, "0A14": 168,
    "0A15": 110, "0A16": 110,
}


def drop_page(rgb: np.ndarray) -> np.ndarray:
    """Paint border-connected page pixels white, matching the 0A0C export.

    The page is whatever color touches the border, not every light pixel.
    A darkest>90 cut also matches grey cloth that touches a white board.
    A darkest>230 cut misses JPEG paper that sits around 238 and comes back
    as speckles after the Lanczos.
    """
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    darkest = rgb.min(axis=2)
    border = np.zeros(chroma.shape, dtype=bool)
    border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    page_color = np.median(rgb[border], axis=0)
    distance = np.max(np.abs(rgb.astype(np.int16) - page_color.astype(np.int16)), axis=2)
    light_page = distance <= 18
    dark_page = (chroma <= 22) & (darkest < 40)
    painted = rgb.copy()
    for outside in (light_page, dark_page):
        _, labels = cv2.connectedComponents(outside.astype(np.uint8), connectivity=8)
        drop_ids = np.unique(labels[border & (labels > 0)])
        if len(drop_ids):
            painted[np.isin(labels, drop_ids)] = 255
    return painted


def soft_alpha(rgb: np.ndarray) -> np.ndarray:
    channels = rgb.astype(np.float32)
    darkness = 255.0 - channels.min(axis=2)
    chroma = channels.max(axis=2) - channels.min(axis=2)
    from_color = np.clip((chroma - 8.0) / 12.0, 0.0, 1.0)
    from_shade = np.clip((darkness - 6.0) / 22.0, 0.0, 1.0)
    return np.maximum(from_color, from_shade)


def content_box(alpha: np.ndarray, threshold: float = 0.04) -> tuple[int, int, int, int]:
    ys, xs = np.where(alpha > threshold)
    if len(xs) == 0:
        raise ValueError("master has no foreground")
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def premultiply(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    prem = np.zeros((*rgb.shape[:2], 4), dtype=np.float32)
    prem[:, :, :3] = rgb * alpha[:, :, None]
    prem[:, :, 3] = alpha * 255.0
    return prem


def unpremultiply(prem: np.ndarray) -> np.ndarray:
    alpha = prem[:, :, 3]
    rgb = np.zeros_like(prem[:, :, :3])
    visible = alpha > 0.0
    rgb[visible] = prem[:, :, :3][visible] / (alpha[visible, None] / 255.0)
    out = np.zeros(prem.shape, dtype=np.uint8)
    out[:, :, :3] = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(np.rint(alpha), 0, 255).astype(np.uint8)
    out[out[:, :, 3] == 0, :3] = 0
    return out


def solidify_interior(sprite: np.ndarray) -> np.ndarray:
    """Keep a soft outer rim, and make enclosed pixels opaque.

    A thin metal cap is only edge. Partial alpha there composites with the
    review page and reads as missing paint. Pixels surrounded by the object
    stay at full coverage.
    """
    alpha = sprite[:, :, 3]
    obj = alpha > 32
    count = np.zeros(alpha.shape, dtype=np.uint8)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            count += np.roll(np.roll(obj, dy, 0), dx, 1)
    interior = obj & (count >= 5)
    out = sprite.copy()
    out[interior, 3] = np.maximum(alpha[interior], 230)
    return out


def strip_page_white(sprite: np.ndarray) -> np.ndarray:
    """Clear the near-white ring that touches transparent pixels.

    Lanczos mixes the white page into the outer pixels, and the hard cut then
    keeps that mix as solid white. Only a border-connected component of
    low-chroma light pixels is removed, so candle wax and grey cloth inside
    the silhouette stay.
    """
    rgb = sprite[:, :, :3]
    visible = sprite[:, :, 3] > 0
    chroma = rgb.max(axis=2).astype(np.int16) - rgb.min(axis=2).astype(np.int16)
    darkest = rgb.min(axis=2)
    page = visible & (darkest >= 176) & (chroma <= 24)
    touch = cv2.dilate((~visible).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1)
    touch = touch.astype(bool) & page
    _, labels = cv2.connectedComponents(page.astype(np.uint8), connectivity=8)
    drop_ids = np.unique(labels[touch])
    drop_ids = drop_ids[drop_ids > 0]
    if len(drop_ids) == 0:
        return sprite
    out = sprite.copy()
    out[np.isin(labels, drop_ids)] = 0
    return out


def harden_edge(sprite: np.ndarray) -> np.ndarray:
    """Remove the soft rim left by Lanczos.

    Coverage of at least half stays and becomes fully opaque. The partial ring
    against the object, and any fainter page specks, become transparent. The
    outline is this cut of the downscaled painting, not the original pixel stairs.
    """
    alpha = sprite[:, :, 3]
    keep = alpha >= 128
    out = np.zeros_like(sprite)
    out[keep, :3] = sprite[keep, :3]
    out[keep, 3] = 255
    return out


def master_is_transparent(master_path: Path) -> bool:
    image = Image.open(master_path)
    if "A" not in image.getbands():
        return False
    alpha = np.asarray(image.convert("RGBA"))[:, :, 3]
    covered = float((alpha > 128).mean())
    return int(alpha.min()) < 250 and covered > 0.002


def load_master(master_path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Read a transparent master. Opaque JPEG keeps its RGB for a later alpha write.

    Transparent coverage is the painted alpha, so grey cloth and pale metal are
    not deleted for having low chroma. An opaque board contributes color only.
    """
    image = Image.open(master_path)
    if master_is_transparent(master_path):
        rgba = np.asarray(image.convert("RGBA"))
        alpha = rgba[:, :, 3].astype(np.float32) / 255.0
        rgb = rgba[:, :, :3].copy()
        rgb[alpha == 0] = 0
        return rgb, np.clip(alpha, 0.0, 1.0)
    rgb = drop_page(np.asarray(image.convert("RGB")))
    return rgb, soft_alpha(rgb)


def fit_albedo(source: Image.Image, master_path: Path) -> np.ndarray:
    native_box = source.getbbox()
    if native_box is None:
        raise ValueError(f"{master_path.name}: source sprite is empty")
    box = tuple(value * 4 for value in native_box)
    rgb, alpha = load_master(master_path)
    x0, y0, x1, y1 = content_box(alpha)
    pad = 6
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    crop_rgb = rgb[y0:y1, x0:x1].astype(np.float32)
    crop_alpha = alpha[y0:y1, x0:x1]
    box_w, box_h = box[2] - box[0], box[3] - box[1]
    scale = min(box_w / crop_rgb.shape[1], box_h / crop_rgb.shape[0])
    resized_size = (
        max(1, round(crop_rgb.shape[1] * scale)),
        max(1, round(crop_rgb.shape[0] * scale)),
    )
    prem = premultiply(crop_rgb, crop_alpha)
    resized = np.asarray(
        Image.fromarray(np.clip(np.rint(prem), 0, 255).astype(np.uint8), mode="RGBA").resize(
            resized_size, Image.Resampling.LANCZOS
        ),
        dtype=np.float32,
    )
    sprite = unpremultiply(resized)
    sprite = solidify_interior(sprite)
    canvas = np.zeros((source.height * 4, source.width * 4, 4), dtype=np.uint8)
    ox = box[0] + (box_w - sprite.shape[1]) // 2
    oy = box[1] + (box_h - sprite.shape[0]) // 2
    canvas[oy:oy + sprite.shape[0], ox:ox + sprite.shape[1]] = sprite
    return strip_page_white(harden_edge(canvas))


def blur_channel(values: np.ndarray, radius: float) -> np.ndarray:
    image = Image.fromarray(np.clip(np.rint(values), 0, 255).astype(np.uint8), mode="L")
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)


def blur_sprite(values: np.ndarray, coverage: np.ndarray, radius: float) -> np.ndarray:
    weight = np.clip(coverage, 0.0, 1.0)
    numerator = blur_channel(values * weight, radius)
    denominator = blur_channel(weight * 255.0, radius) / 255.0
    return numerator / np.maximum(denominator, 1e-3)


def auxiliary(rgba: np.ndarray, code: str, material: str = "detail") -> dict[str, np.ndarray]:
    alpha = rgba[:, :, 3]
    visible = alpha > 0
    rgb = rgba[:, :, :3].astype(np.float32)
    grey = rgb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    coverage = alpha.astype(np.float32) / 255.0
    fine = blur_sprite(grey, coverage, 1.15)
    base = blur_sprite(grey, coverage, 4.5)
    relief = np.zeros_like(grey)
    relief[visible] = np.clip((fine - base)[visible], -28, 28)
    height = np.clip(relief / 46.0, -0.55, 0.55)

    def neighbor(axis: int, shift: int) -> np.ndarray:
        sample = np.roll(height, shift, axis)
        valid = np.roll(visible, shift, axis)
        edge = [slice(None), slice(None)]
        edge[axis] = 0 if shift > 0 else -1
        valid[tuple(edge)] = False
        return np.where(valid, sample, height)

    dx = (neighbor(1, -1) - neighbor(1, 1)) * 0.9
    dy = (neighbor(0, -1) - neighbor(0, 1)) * 0.9
    normal = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    encoded = np.zeros((*alpha.shape, 3), dtype=np.uint8)
    encoded[:, :] = (128, 128, 255)
    encoded[visible] = np.clip(np.rint((normal[visible] * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)

    recess = np.clip(-relief / 28.0, 0.0, 1.0)
    rough_value = float(ROUGHNESS.get(code, MATERIAL_ROUGHNESS.get(material, 168)))
    rough = np.full(alpha.shape, rough_value, dtype=np.float32)
    if code == "09A8":
        metal = visible & (grey > 80)
        rough[metal] = 58
    if code in ("0A17", "0A1A", "0A1B"):
        glass = visible & (rgb[:, :, 0] > 150) & (rgb[:, :, 0] > rgb[:, :, 2] + 40)
        rough[visible] = 86
        rough[glass] = 40
    if code in ("099F", "09A0"):
        glass = visible & (grey < 120)
        rough[glass] = 48
    if code in ("0A12", "0A13", "0A14"):
        flame = visible & (rgb[:, :, 0] > 150) & (rgb[:, :, 0] > rgb[:, :, 2] * 1.4)
        rough[flame] = 210
        rough[visible & ~flame] = 150
    rough = np.clip(rough + recess * 18.0, 20, 235)
    rough_img = np.full(alpha.shape, np.uint8(rough_value), dtype=np.uint8)
    rough_img[visible] = np.clip(np.rint(rough[visible]), 0, 255).astype(np.uint8)

    ao = np.full(alpha.shape, 255, dtype=np.uint8)
    ao[visible] = np.clip(np.rint(255.0 - recess[visible] * 78.0), 150, 255).astype(np.uint8)
    faces = np.where(visible, 85, 0).astype(np.uint8)
    return {"normal": encoded, "roughness": rough_img, "ao": ao, "faces": faces}


def save_l(path: Path, values: np.ndarray) -> None:
    Image.fromarray(values, mode="L").save(path)


def publish(code: str, master_path: Path) -> dict:
    pending = queue.read_json(queue.PENDING_JSON)
    item = next(entry for entry in pending["items"] if entry["hex"] == code)
    source_path = CATALOG / item["sourcePng"]
    source = Image.open(source_path)
    albedo = fit_albedo(source, master_path)
    if albedo.shape[:2] != (source.height * 4, source.width * 4):
        raise RuntimeError(f"{code}: canvas is not 4× the source")
    if np.any(albedo[albedo[:, :, 3] == 0][:, :3] != 0):
        raise RuntimeError(f"{code}: transparent pixels kept color")
    partial = int(((albedo[:, :, 3] > 0) & (albedo[:, :, 3] < 255)).sum())
    levels = int(np.unique(albedo[:, :, 3]).size)
    if partial != 0 or levels != 2:
        raise RuntimeError(f"{code}: soft rim remained")

    out = queue.REVIEW_DIR / code
    out.mkdir(parents=True, exist_ok=True)
    archived = out / "master.jpg"
    if master_path.resolve() != archived.resolve():
        shutil.copyfile(master_path, archived)
    Image.fromarray(albedo, mode="RGBA").save(out / f"{code}-albedo.png")
    maps = auxiliary(albedo, code, item["material"] or "detail")
    Image.fromarray(maps["normal"], mode="RGB").save(out / f"{code}-normal.png")
    save_l(out / f"{code}-roughness.png", maps["roughness"])
    save_l(out / f"{code}-ao.png", maps["ao"])
    save_l(out / f"{code}-faces.png", maps["faces"])

    visible = albedo[:, :, 3] > 0
    colors = len(np.unique(albedo[:, :, :3][visible].reshape(-1, 3), axis=0))
    record = {
        "queue": item["queue"],
        "graphic": item["graphic"],
        "hex": code,
        "name": item["name"],
        "width": item["width"],
        "height": item["height"],
        "material": item["material"] or "detail",
        "bucket": item["bucket"],
        "bucketLabel": item["bucketLabel"],
        "batch": item.get("batch", 1),
        "colors": colors,
        "alphaLevels": int(np.unique(albedo[:, :, 3]).size),
        "partialPixels": partial,
        "master": str(archived),
    }
    review = queue.read_json(queue.REVIEW_JSON) if queue.REVIEW_JSON.exists() else {"items": []}
    review["items"] = [entry for entry in review.get("items", []) if entry.get("hex") != code]
    review["items"].append(record)
    review["items"].sort(key=lambda entry: entry.get("queue", 0))
    queue.write_json(queue.REVIEW_JSON, review)
    (out / "notes.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    return record


if __name__ == "__main__":
    code = sys.argv[1].upper()
    master = Path(sys.argv[2])
    print(publish(code, master))
