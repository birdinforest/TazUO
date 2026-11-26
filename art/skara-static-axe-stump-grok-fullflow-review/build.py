"""Align the v1 axe-stump master onto the original 0x0E56 alpha."""
import json
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
SOURCE = OUT / "static-0E56.png"
MASTER = OUT / "grok-v1-master.jpg"
PREVIOUS = OUT / "0E56-previous.png"
CANVAS = (188, 252)
CHIP_AREA = 1500


def components(mask, min_area):
    count, labels, stats, centers = cv2.connectedComponentsWithStats(mask.astype("uint8"), 8)
    body = 1 + stats[1:, cv2.CC_STAT_AREA].argmax()
    chips = [i for i in range(1, count) if i != body and stats[i, cv2.CC_STAT_AREA] >= min_area]
    return labels, stats, centers, body, chips


def nearest_color(rgb, reliable, target):
    filled = rgb.copy()
    distances = np.zeros(target.shape[:2], dtype=np.float32)
    if np.any(target & ~reliable):
        dist, nearest = cv2.distanceTransformWithLabels(
            (~reliable).astype("uint8"), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
        )
        palette = np.zeros((int(nearest.max()) + 1, 3), dtype=np.uint8)
        palette[nearest[reliable]] = rgb[reliable]
        fill = target & ~reliable
        filled[fill] = palette[nearest[fill]]
        distances[fill] = dist[fill]
    return filled, distances


def matte(rgb):
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    neutral = (rgb.min(axis=2) >= 248) & (chroma <= 10)
    return ~neutral


def sample_part(paint, donor_labels, donor_id, target_mask):
    dx, dy, dw, dh = cv2.boundingRect((donor_labels == donor_id).astype("uint8"))
    sx, sy, sw, sh = cv2.boundingRect(target_mask.astype("uint8"))
    color = paint[dy:dy + dh, dx:dx + dw]
    mask = donor_labels[dy:dy + dh, dx:dx + dw] == donor_id
    rgba = Image.fromarray(np.dstack((color, mask.astype(np.uint8) * 255)))
    resized = np.asarray(rgba.resize((sw, sh), Image.Resampling.LANCZOS))
    local_target = target_mask[sy:sy + sh, sx:sx + sw]
    reliable = (resized[..., 3] >= 248) & local_target
    repaired, distances = nearest_color(resized[..., :3], reliable, local_target)
    return repaired, distances, local_target, (sx, sy, sw, sh)


def comparison(images, background, output, game_size):
    width, height = images[0][1].size
    cell = width + 28
    label = "#9b7657" if background == "#26231e" else "#41372e"
    sheet = Image.new("RGBA", (cell * len(images), height + 150), background)
    draw = ImageDraw.Draw(sheet)
    for col, (title, image) in enumerate(images):
        x = col * cell + 14
        draw.text((x, 8), title, fill=label)
        sheet.alpha_composite(image, (x, 28))
        draw.text((x, height + 40), f"Game size ({game_size[0]} x {game_size[1]})", fill=label)
        sheet.alpha_composite(image.resize(game_size, Image.Resampling.BOX), (x, height + 62))
    sheet.convert("RGB").save(output)


def main():
    start = perf_counter()
    original = Image.open(SOURCE).convert("RGBA")
    previous = Image.open(PREVIOUS).convert("RGBA")
    assert original.size == (47, 63)
    assert previous.size == CANVAS
    source_alpha = np.asarray(original.getchannel("A"))
    alpha = np.asarray(original.getchannel("A").resize(CANVAS, Image.Resampling.NEAREST))
    raw = np.asarray(Image.open(MASTER).convert("RGB"))
    foreground = matte(raw)
    src_labels, src_stats, src_centers, src_body, src_chips = components(alpha >= 128, 1)
    donor_labels, donor_stats, donor_centers, donor_body, donor_chips = components(foreground, CHIP_AREA)
    if len(src_chips) != 9 or len(donor_chips) != 9:
        raise SystemExit(f"chip count source {len(src_chips)} donor {len(donor_chips)}")

    scale = src_stats[src_body, 2:4] / donor_stats[donor_body, 2:4]
    estimate = (donor_centers - donor_stats[donor_body, :2]) * scale + src_stats[src_body, :2]
    pairs = sorted(
        (float(np.linalg.norm(estimate[donor] - src_centers[source])), source, donor)
        for source in src_chips for donor in donor_chips
    )
    matches = {src_body: donor_body}
    for _, source_id, donor_id in pairs:
        if source_id not in matches and donor_id not in matches.values():
            matches[source_id] = donor_id
    if len(matches) != 10:
        raise SystemExit(f"matched {len(matches)} parts")

    rgb = np.zeros((*alpha.shape, 3), dtype=np.uint8)
    distances = np.zeros(alpha.shape, dtype=np.float32)
    extended = np.zeros(alpha.shape, dtype=bool)
    for source_id, donor_id in matches.items():
        repaired, dist, local, (sx, sy, sw, sh) = sample_part(
            raw, donor_labels, donor_id, src_labels == source_id
        )
        rgb[sy:sy + sh, sx:sx + sw][local] = repaired[local]
        distances[sy:sy + sh, sx:sx + sw][local] = dist[local]
        extended[sy:sy + sh, sx:sx + sw] = local & (dist > 0)

    # The small grey axe head is a source landmark. Its color comes from the painted metal.
    source = np.asarray(original)
    chroma = source[..., :3].max(axis=2) - source[..., :3].min(axis=2)
    luma = source[..., :3].mean(axis=2)
    metal = (source[..., 3] > 0) & (chroma <= 18) & (luma >= 60) & (luma <= 160)
    metal_target = np.asarray(
        Image.fromarray(metal.astype(np.uint8) * 255).resize(CANVAS, Image.Resampling.NEAREST)
    ) > 0
    master_chroma = raw.max(axis=2) - raw.min(axis=2)
    master_luma = raw.mean(axis=2)
    master_metal = foreground & (master_chroma <= 22) & (master_luma >= 80) & (master_luma <= 190)
    # Keep the head, which sits in the upper portion of the stump, not grey bark specks.
    body_top = donor_stats[donor_body, cv2.CC_STAT_TOP]
    body_height = donor_stats[donor_body, cv2.CC_STAT_HEIGHT]
    upper = np.arange(raw.shape[0])[:, None] < body_top + body_height * 0.45
    master_metal &= upper
    if master_metal.any():
        metal_color = np.median(raw[master_metal], axis=0).astype(np.uint8)
        rgb[metal_target] = metal_color
    else:
        metal_color = np.array([0, 0, 0], dtype=np.uint8)

    rgb[alpha == 0] = 0
    candidate = Image.fromarray(np.dstack((rgb, alpha)))
    candidate.save(OUT / "0E56-v1.png")

    logical = np.asarray(candidate.resize(original.size, Image.Resampling.BOX))
    record = {
        "graphic": "0x0E56",
        "source_size": [47, 63],
        "target_size": list(CANVAS),
        "draw_offset": [-1, -19],
        "components": 10,
        "chips": 9,
        "master_file": MASTER.name,
        "master_size": [int(raw.shape[1]), int(raw.shape[0])],
        "master_format": "JPEG",
        "resample": "one Lanczos pass per component from the matted master onto that component's 4x box",
        "alpha": "exact 4x nearest-neighbor of static-0E56.png; transparent RGB zero",
        "metal_landmark_pixels": int(metal_target.sum()),
        "metal_color_from_master": metal_color.tolist(),
        "extended_pixels": int(extended.sum()),
        "extended_distance_max": float(distances.max()),
        "extended_distance_mean": float(distances[extended].mean()) if extended.any() else 0,
        "alpha_xor": int(np.count_nonzero(alpha != np.asarray(candidate.getchannel("A")))),
        "logical_silhouette_xor": int(np.count_nonzero((logical[..., 3] >= 128) != (source_alpha >= 128))),
        "invisible_colored_pixels": int(np.count_nonzero((alpha == 0) & (rgb.max(axis=2) > 0))),
        "automatic_processing_seconds": round(perf_counter() - start, 3),
        "manual_paint_seconds": 0,
        "generations": 1,
        "selected_generation": "v1",
        "runtime_imported": False,
    }
    (OUT / "verification.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record, indent=2))
    images = [
        ("Original", original.resize(CANVAS, Image.Resampling.NEAREST)),
        ("Previous HD", previous),
        ("Candidate v1", candidate),
    ]
    comparison(images, "#ddd7c9", OUT / "comparison-light.png", original.size)
    comparison(images, "#26231e", OUT / "comparison-dark.png", original.size)


if __name__ == "__main__":
    main()
