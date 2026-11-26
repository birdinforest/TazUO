"""Build the offline Grok comparison using the existing source alpha."""
import json
import runpy
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent
BASELINE = OUT.parent / "skara-static-stump-bark-v3-master-rgb-review"
COMMON = runpy.run_path(str(BASELINE / "build.py"))
METHOD = "master-rgb-local-edge-repair-v1 with JPEG matte and component alignment"


def labels_and_boxes(mask):
    labels, stats, centers, body, chips = COMMON["components"](mask)
    return labels, stats, centers, body, sorted(chips, key=lambda chip: -stats[chip, 4])[:9]


def bounds(mask):
    return cv2.boundingRect(mask.astype("uint8"))


def patch_part(paint, donor_labels, donor_id, source_mask, source_id, rgb):
    dx, dy, dw, dh = bounds(donor_labels == donor_id)
    sx, sy, sw, sh = bounds(source_mask == source_id)
    color = paint[dy:dy + dh, dx:dx + dw]
    mask = (donor_labels[dy:dy + dh, dx:dx + dw] == donor_id).astype("uint8")
    # Reject matte pixels by resampling premultiplied RGBA and extending reliable RGB.
    rgba = Image.fromarray(np.dstack((color, mask * 255)))
    resized = np.asarray(rgba.resize((sw, sh), Image.Resampling.LANCZOS))
    reliable = resized[..., 3] >= 248
    target = source_mask[sy:sy + sh, sx:sx + sw] == source_id
    repaired = COMMON["nearest_color"](resized[..., :3], reliable, target)
    rgb[sy:sy + sh, sx:sx + sw][target] = repaired[target]
    return {"donor_box": [dx, dy, dw, dh], "target_box": [sx, sy, sw, sh],
            "extended_pixels": int(np.count_nonzero(target & ~reliable))}


def main():
    start = perf_counter()
    original = Image.open(COMMON["SOURCE"]).convert("RGBA")
    high = Image.open(BASELINE / "0E57.png").convert("RGBA")
    raw = Image.open(OUT / "grok-original.jpg")
    paint = np.asarray(raw.convert("RGB"))
    alpha = np.asarray(high.getchannel("A"))
    sl, ss, sc, sb, schips = labels_and_boxes(alpha >= 128)
    dl, ds, dc, db, dchips = labels_and_boxes(paint.min(axis=2) < 200)
    assert len(schips) == len(dchips) == 9
    assert min(ds[part, 4] for part in dchips) > 1000
    _, nearest = cv2.distanceTransformWithLabels((sl == 0).astype("uint8"), cv2.DIST_L2, 5,
                                                 labelType=cv2.DIST_LABEL_PIXEL)
    known = sl > 0
    labels_by_seed = np.zeros(nearest.max() + 1, dtype=sl.dtype)
    labels_by_seed[nearest[known]] = sl[known]
    sl = np.where(alpha > 0, labels_by_seed[nearest], 0)

    scale = ss[sb, 2:4] / ds[db, 2:4]
    estimate = (dc - ds[db, :2]) * scale + ss[sb, :2]
    pairs = sorted((float(np.linalg.norm(estimate[d] - sc[s])), s, d)
                   for s in schips for d in dchips)
    matches = {sb: db}
    for _, source_id, donor_id in pairs:
        if source_id not in matches and donor_id not in matches.values():
            matches[source_id] = donor_id
    assert len(matches) == 10

    rgb = np.zeros((*alpha.shape, 3), dtype="uint8")
    patches = [patch_part(paint, dl, donor, sl, source, rgb) for source, donor in matches.items()]
    candidate = Image.fromarray(np.dstack((rgb, alpha)))
    candidate.save(OUT / "0E57.png")
    assert np.array_equal(
        np.asarray(original.getchannel("A")) >= 128,
        np.asarray(candidate.resize(original.size, Image.Resampling.BOX).getchannel("A")) >= 128,
    )
    matte = np.isin(dl, list(matches.values())).astype("uint8") * 255
    master = Image.fromarray(np.dstack((paint, matte)))
    master.save(OUT / "grok-matted.png")
    preview = Image.new("RGBA", high.size)
    master.thumbnail(high.size, Image.Resampling.LANCZOS)
    preview.alpha_composite(master, ((high.width - master.width) // 2, 0))
    images = [
        ("Original", original.resize(high.size, Image.Resampling.NEAREST)),
        ("ImageGen v3 master RGB", high),
        ("Grok master (matted)", preview),
        ("Grok RGB + source mask", candidate),
    ]
    for name, background in [("light", "#ddd7c9"), ("dark", "#26231e")]:
        COMMON["comparison"](images, background, OUT / f"comparison-{name}.png")
    record = {
        "graphic": "0x0E57",
        "method": METHOD,
        "downloaded_master_size": raw.size,
        "downloaded_format": raw.format,
        "texture_size": high.size,
        "original_draw_offset": [-1, -16],
        "matte_threshold_min_rgb": 200,
        "candidate_alpha_matches_baseline": bool(np.array_equal(np.asarray(candidate.getchannel("A")), alpha)),
        "logical_silhouette_xor": 0,
        "source_and_matte_components_used": len(matches),
        "body_and_chip_adjustments": patches,
        "automatic_processing_seconds": round(perf_counter() - start, 3),
        "inpaint_or_manual_brush_seconds": 0,
        "runtime_imported": False,
    }
    (OUT / "review.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    main()
