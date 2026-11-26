"""Keep the locked board's paint and use MUL data only for alpha and structure."""

import argparse
from importlib import import_module
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


locked = import_module("bake-dragon-walk-locked-grid")
detail, full, walk, audit = locked.detail, locked.full, locked.walk, locked.audit
master_tools = locked.master_tools
LEVELS = (.28, .52, .76)


def source_regions(rgb):
    r, g, b = np.moveaxis(rgb, 2, 0)
    classes = np.zeros(r.shape, np.uint8)
    classes[g > .40*r] = 1
    classes[(r > 82) & (g > .58*r) & (b > .37*r)] = 2
    return classes


def nearest(seed, pigment):
    _, labels = cv2.distanceTransformWithLabels(1-seed.astype(np.uint8), cv2.DIST_L2,
                                               5, labelType=cv2.DIST_LABEL_PIXEL)
    colors = np.vstack(([[0, 0, 0]], pigment[seed])).astype(np.float32)
    return colors[labels]


def fill_board(draft, structure, alpha):
    pigment = draft[..., :3].astype(np.float32)
    visible = alpha > 0
    painted = (draft[..., 3] >= 227) & (alpha > .4)
    # Source classes choose a donor region. Colors for every class still
    # originate in the painted cell, including pixels under narrow claws.
    classes = source_regions(structure)
    rgb = nearest(painted, pigment)
    for label in np.unique(classes):
        region = classes == label
        donors = painted & region
        if donors.any():
            filled = nearest(donors, pigment)
            rgb[region] = filled[region]
    rgb[painted] = pigment[painted]
    rgb[~visible] = 0
    return rgb, painted


def repair(rgb, structure, alpha, level):
    luma = detail.gray(rgb)
    source = detail.gray(structure)
    # Structural response is a scalar contrast adjustment. No source RGB,
    # fallback sprite, or differently positioned painting enters this composite.
    art_medium = detail.blur_inside(luma, alpha, 3.1) - detail.blur_inside(luma, alpha, 10)
    src_medium = detail.blur_inside(source, alpha, 3.1) - detail.blur_inside(source, alpha, 10)
    art_coarse = detail.blur_inside(luma, alpha, 7) - detail.blur_inside(luma, alpha, 22)
    src_coarse = detail.blur_inside(source, alpha, 7) - detail.blur_inside(source, alpha, 22)
    medium = np.clip(.90*src_medium-art_medium, -26, 26)
    coarse = np.clip(.9*src_coarse-art_coarse, -29, 29)
    strength = np.clip((alpha-.25)/.70, 0, 1)
    scale = 1 + level*strength*(.72*medium + .28*coarse) / np.maximum(luma, 24)
    return rgb*np.clip(scale[..., None], .78, 1.30)


def bake(root, output, hues):
    old_review = root/"dragon-walk-locked-grid-review"
    compare_pack = root/"dragon-walk-masters-review"
    source_dir = root/"source"
    meta = json.loads((source_dir/"source-manifest.json").read_text())
    frames = [f for t in meta["targets"] if t["graphic"] == "0x003D"
              for f in t["frames"] if (f["group"], f["direction"]) == (0, 2)]
    assert [f["frame"] for f in frames] == list(range(10))
    cv2.setNumThreads(1)
    sources, signals, rects = full.place(frames, source_dir)
    layout = full.read_rgba(old_review/"source-grid.png")
    with Image.open(old_review/"painted-grid.png") as sheet:
        board = np.asarray(sheet.convert("RGBA").resize((locked.CELL*10, locked.CELL*4), Image.Resampling.LANCZOS))
    batches = {key: [] for key in ("previous", "board_only", *LEVELS)}
    coverage = []
    for i, (frame, original) in enumerate(zip(frames, sources, strict=True)):
        h, w = original.shape[:2]
        draft, _ = locked.extract(board, layout, frame, original)
        structure, alpha = walk.rgba_sample(original, walk.grids(w, h, 4))
        alpha8 = np.rint(alpha*255).astype(np.uint8)
        base, painted = fill_board(draft, structure, alpha)
        coverage.append(round(float(painted[alpha8 >= 128].mean()), 6))
        batches["previous"].append(audit.read(compare_pack/"frames-4x"/f"frame-{i:02d}.png"))
        batches["board_only"].append(locked.pack(base, alpha8))
        for level in LEVELS:
            edited = locked.pack(repair(base, structure, alpha, level), alpha8)
            batches[level].append(detail.repaint.finish_scale_pixels(edited, original))
    motion = full.motion_maps(signals, cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM), cyclic=True)
    report = {}
    raw = batches["board_only"]
    for key, images in batches.items():
        fine = detail.aggregate([detail.measure(im) for im in images])
        luma = master_tools.temporal_luma(images, rects, signals[0].shape, motion)
        deviations = [float(abs(detail.gray(a)-detail.gray(b))[a[..., 3] > 247].mean())
                      for a, b in zip(raw, images, strict=True)]
        report[key] = {
            "detail": fine, "transition_luma": luma, "mean_transition_luma": float(np.mean(luma)),
            "mean_luma_difference_from_board": float(np.mean(deviations)),
            "whole_spot_hits": [audit.count_spots(im, src, whole=True) for im, src in zip(images, sources, strict=True)],
            "near_leg_hits": [audit.count_spots(im, src) for im, src in zip(images, sources, strict=True)],
        }
    # Keep the candidate's fine texture and visual color close to the
    # original board, then choose the lowest aligned transition error.
    eligible = [k for k in LEVELS if report[k]["mean_luma_difference_from_board"] <= 10
                and all(report[k]["detail"][zone][0] >= pair[0]*.80
                        for zone, pair in report["board_only"]["detail"].items())]
    selected = min(eligible, key=lambda k: report[k]["mean_transition_luma"]) if eligible else None
    detail.write_data(output/"audit.json", {"selected": selected, "paint_coverage_by_frame": coverage,
                      "results": report, "registered_or_copied_previous_rgb": False})
    if selected is None:
        raise ValueError("No candidate meets board preservation limits")
    results = []
    for frame, original, rgba in zip(frames, sources, batches[selected], strict=True):
        master = Image.fromarray(rgba)
        row = {key: frame[key] for key in ("group", "direction", "frame")}
        for density, sprite in ((4, master), (2, master.resize((master.width//2, master.height//2), Image.Resampling.BOX))):
            path = Path(f"frames-{density}x", f"frame-{frame['frame']:02d}.png")
            (output/path).parent.mkdir(parents=True, exist_ok=True)
            row[f"{density}x"] = full.save_frame(frame, path, density, np.asarray(sprite), original, 0)
            del row[f"{density}x"]["meanMasterWeight"]
            assert np.array_equal(np.asarray(sprite)[..., 3], audit.read(compare_pack/path)[..., 3])
            sprite.save(output/path)
        results.append(row)
    detail.write_data(output/"manifest.json", {"graphic": "0x003D", "assetVersion": "5.0.0-walk-locked-grid.2",
                      "paint_source": "../dragon-walk-locked-grid-review/painted-grid.png",
                      "runtimeImported": False, "selected_structure_strength": selected, "frames": results})
    detail.previews(output, sources, rects, list(zip(batches["previous"], raw, batches[selected], strict=True)),
                    signals[0].shape, hues.read_bytes(),
                    ("Source MUL", "Multiple masters .5", "Board with source alpha", "Board with structure correction"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("hues", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    bake(args.workspace, args.output, args.hues)
