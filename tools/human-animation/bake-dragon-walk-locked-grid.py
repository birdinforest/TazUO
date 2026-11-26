"""Test painting in the original ten crop coordinates with source-locked alpha."""

import argparse
from importlib import import_module
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


detail = import_module("bake-dragon-walk-detail-review")
master_tools = import_module("bake-dragon-walk-masters")
full, walk, audit = detail.full, detail.walk, detail.audit
CELL = 500
MIXES = (.18, .36, .60)


def extract(board, layout, frame, source):
    index = frame["frame"]
    y, x = divmod(index, 5)
    cell = layout[y*CELL:(y+1)*CELL, x*CELL:(x+1)*CELL]
    h, w = source.shape[:2]
    left, top = (CELL-w*2)//2, (CELL-h*2)//2
    expected = Image.fromarray(source).resize((w*2, h*2), Image.Resampling.NEAREST)
    assert np.array_equal(cell[top:top+h*2, left:left+w*2], np.asarray(expected)), index
    painted = board[y*CELL*2:(y+1)*CELL*2, x*CELL*2:(x+1)*CELL*2]
    reference = np.zeros(painted.shape[:2], bool)
    reference[top*2:(top+h*2)*2, left*2:(left+w*2)*2] = np.asarray(
        Image.fromarray(source).resize((w*4, h*4), Image.Resampling.NEAREST))[..., 3] >= 128
    visible = painted[..., 3] >= 128
    union = np.count_nonzero(reference | visible)
    offset = np.argwhere(visible).mean(axis=0) - np.argwhere(reference).mean(axis=0) if visible.any() else [None, None]
    crop = painted[top*2:(top+h*2)*2, left*2:(left+w*2)*2].copy()
    lower = np.s_[top*2+int(h*4*.72):(top+h*2)*2, left*2:left*2+int(w*4*.59)]
    legs = reference[lower] | visible[lower]
    return crop, {
        "raw_iou": float(np.count_nonzero(reference & visible) / max(union, 1)),
        "raw_leg_iou": float(np.count_nonzero(reference[lower] & visible[lower]) / max(legs.sum(), 1)),
        "raw_centroid_offset_yx_at_4x": [round(float(v), 3) if v is not None else None for v in offset],
        "raw_paint_outside_source_fraction": float(np.count_nonzero(visible & ~reference) / max(visible.sum(), 1)),
    }


def material(rgb):
    return np.clip((rgb[..., 1]-.33*rgb[..., 0]-3)/30, 0, 1)


def pack(rgb, alpha):
    rgba = np.dstack((np.rint(np.clip(rgb, 0, 255)).astype(np.uint8), alpha))
    rgba[alpha == 0, :3] = 0
    return rgba


def preserve_confirmed_colors(pixels, base, source):
    baseline_hits = audit.spot_mask(base, source)
    repaired = master_tools.guard_new_spots(pixels, base, source, baseline_hits)
    # The detector uses 23-pixel medians. If a new hit remains, restore
    # its measuring neighborhood as well as the sample itself.
    kernel = np.ones((25, 25), np.uint8)
    for _ in range(4):
        fresh = audit.spot_mask(repaired, source) & ~baseline_hits
        if not fresh.any():
            break
        restored = cv2.dilate(fresh.astype(np.uint8), kernel) > 0
        repaired[restored] = base[restored]
    return repaired


def mix_paint(source, base, draft):
    h, w = source.shape[:2]
    rgb, alpha = walk.rgba_sample(source, walk.grids(w, h, 4))
    alpha8 = np.rint(alpha*255).astype(np.uint8)
    assert np.array_equal(alpha8, base[..., 3])
    art = draft[..., :3].astype(np.float32)
    old = base[..., :3].astype(np.float32)
    # This control uses the locked alpha with no anatomical guard.
    hard = pack(np.where(draft[..., 3:4] >= 228, art, old), alpha8)
    valid = (draft[..., 3] >= 235) & (alpha8 == 255)
    valid &= abs(material(rgb)-material(art)) < .28
    valid &= (art[..., 2] < .52*art[..., 0]) | (rgb[..., 2] > .45*rgb[..., 0])
    field = cv2.erode(valid.astype(np.float32), np.ones((7, 7), np.uint8))
    # Block transfer at the old interior forms, especially the eye, jaw,
    # ribs and claws, where a displaced repaint would double the line.
    old_tone, new_tone = detail.gray(old), detail.gray(art)
    old_form = detail.blur_inside(old_tone, alpha, 2.5) - detail.blur_inside(old_tone, alpha, 8)
    new_form = detail.blur_inside(new_tone, field, 2.5) - detail.blur_inside(new_tone, field, 8)
    match = np.clip((22-abs(old_form-new_form))/20, 0, 1)
    structure = np.clip((28-abs(old_form))/24, .12, 1)
    trust = cv2.GaussianBlur(field*match*structure, (0, 0), 1.15)*field
    # Favor the new high frequency surface over its broadly positioned shading.
    new_fine = detail.blur_inside(new_tone, field, 1) - detail.blur_inside(new_tone, field, 3.1)
    delta = .85*np.clip(new_fine, -15, 15)[..., None] + .15*np.clip(art-old, -27, 27)
    variants = {}
    for gain in MIXES:
        pixels = pack(old + delta*(gain*trust)[..., None], alpha8)
        variants[gain] = preserve_confirmed_colors(pixels, base, source)
    return hard, variants, float(trust[alpha8 >= 128].mean())


def bake(root, output, hues):
    original = root/"source"
    old_pack = root/"dragon-walk-masters-review"
    manifest = json.loads((original/"source-manifest.json").read_text())
    frames = [f for t in manifest["targets"] if t["graphic"] == "0x003D"
              for f in t["frames"] if (f["group"], f["direction"]) == (0, 2)]
    assert [f["frame"] for f in frames] == list(range(10))
    cv2.setNumThreads(1)
    sources, signals, rects = full.place(frames, original)
    layout = full.read_rgba(output/"source-grid.png")
    with Image.open(output/"painted-grid.png") as im:
        generated_size = im.size
        board = np.asarray(im.convert("RGBA").resize((CELL*10, CELL*4), Image.Resampling.LANCZOS))
    groups = {key: [] for key in ("baseline", "locked_cut", *MIXES)}
    tests = []
    for frame, source in zip(frames, sources, strict=True):
        base = audit.read(old_pack/"frames-4x"/f"frame-{frame['frame']:02d}.png")
        draft, measurements = extract(board, layout, frame, source)
        hard, variants, coverage = mix_paint(source, base, draft)
        for key, value in (("baseline", base), ("locked_cut", hard), *variants.items()):
            groups[key].append(value)
        tests.append({"frame": frame["frame"], **measurements, "mean_usable_paint": coverage})
    motion = full.motion_maps(signals, cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM), cyclic=True)
    report = {}
    for key, images in groups.items():
        metrics = detail.aggregate([detail.measure(im) for im in images])
        spots = [audit.count_spots(im, src, whole=True) for im, src in zip(images, sources, strict=True)]
        near = [audit.count_spots(im, src) for im, src in zip(images, sources, strict=True)]
        report[key] = {"detail": metrics, "whole_spot_hits": spots, "near_leg_spot_hits": near,
                       "aligned_transition_luma": master_tools.temporal_luma(images, rects, signals[0].shape, motion)}
    ref = report["baseline"]
    eligible = [key for key in MIXES if not any(report[key]["near_leg_spot_hits"])
                and sum(report[key]["whole_spot_hits"]) <= sum(ref["whole_spot_hits"])
                and np.mean(report[key]["aligned_transition_luma"]) <= np.mean(ref["aligned_transition_luma"])*1.02
                and all(.98 <= value/ref["detail"][zone][band] <= 1.06
                        for zone, pair in report[key]["detail"].items() for band, value in enumerate(pair))]
    selected = max(eligible) if eligible else None
    detail.write_data(output/"audit.json", {"generated_size": generated_size, "layout_size": [2500, 1000],
                      "output_grid_normalization": [5000, 2000], "selected": selected, "results": report, "frames": tests})
    if selected is None:
        raise ValueError("No guarded candidate passed the baseline gates")
    winner = groups[selected]
    records = []
    for frame, source, image in zip(frames, sources, winner, strict=True):
        master = Image.fromarray(image)
        item = {key: frame[key] for key in ("group", "direction", "frame")}
        for density, sprite in ((4, master), (2, master.resize((master.width//2, master.height//2), Image.Resampling.BOX))):
            path = Path(f"frames-{density}x", f"frame-{frame['frame']:02d}.png")
            (output/path).parent.mkdir(parents=True, exist_ok=True)
            rgba = np.asarray(sprite)
            assert np.array_equal(rgba[..., 3], audit.read(old_pack/path)[..., 3])
            item[f"{density}x"] = full.save_frame(frame, path, density, rgba, source, 0)
            del item[f"{density}x"]["meanMasterWeight"]
            sprite.save(output/path)
        records.append(item)
    detail.write_data(output/"manifest.json", {"graphic": "0x003D", "assetVersion": "5.0.0-walk-locked-grid.1",
                      "runtimeImported": False, "selected_mix": selected, "frames": records})
    detail.previews(output, sources, rects, list(zip(groups["baseline"], groups["locked_cut"], winner, strict=True)),
                    signals[0].shape, hues.read_bytes(),
                    ("Source MUL", "Multiple masters .5", "Locked cut", "Locked paint + structure guard"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("hues", type=Path)
    args = parser.parse_args()
    bake(args.workspace, args.output, args.hues)
