"""Bake both known dragon graphics and validate each action/direction as a unit."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
import json
import os
from pathlib import Path
import shutil

import cv2
import numpy as np
from PIL import Image


detail = import_module("bake-dragon-walk-detail-review")
mounted = import_module("bake-mounted-dragon-review")
master_tools = import_module("bake-dragon-walk-masters")
viewer = import_module("make-dragon-full-review")
full, walk, audit = detail.full, detail.walk, detail.audit
TARGETS = {
    "0x003D": ("dragon-003d-full-review", full.ACTIONS, (0, 19), "hook", (3, 5, 6, 8)),
    "0x0249": ("dragon-0249-mounted-review", mounted.ACTIONS, (0, 1), "riding", (0, 2, 5, 8)),
}
LEVELS = (.66, .30)
VERSION = "6.0.0-dragon-batch-review.1"


def key(row):
    return row["group"], row["direction"], row["frame"]


def guide_paths(root, graphic, frames):
    package = root / TARGETS[graphic][0]
    previous = {key(f): f for f in json.loads((package/"manifest.json").read_text())["frames"]}
    chosen = [(package, previous[key(f)]) for f in frames]
    # The recent unmounted sample has stronger local structural checks.
    if graphic == "0x003D" and key(frames[0])[:2] == (0, 2):
        sample = root/"dragon-walk-masters-review"
        chosen = [(sample, f) for f in json.loads((sample/"manifest.json").read_text())["frames"]]
    assert [key(f) for _, f in chosen] == [key(f) for f in frames]
    return chosen, previous


def mapped_luma(previous, old_rect, current_rect, mapping, target_shape):
    px, py, _, _ = old_rect
    x, y, w, h = current_rect
    uv, confidence = mapping
    coords = walk.grids(w, h, 4)
    warped = walk.remap(uv[y:y+h, x:x+w], coords, border=cv2.BORDER_REPLICATE)
    warped = (warped-np.array([px, py], np.float32)+.5)*4-.5
    alpha = walk.remap(previous[..., 3].astype(np.float32)/255, warped)
    pigment = walk.remap(detail.gray(previous), warped)
    trust = cv2.resize(confidence[y:y+h, x:x+w], target_shape)
    return pigment, trust*(alpha > .98)


def ivory(rgb, alpha):
    red, green, blue = np.moveaxis(rgb.astype(np.float32), 2, 0)
    return ((alpha >= 245) & (red >= 123) & (green > .67*red) &
            (blue > .44*red) & (abs(green-blue) < .39*red))


def pale_clusters(source, alpha):
    mask = ivory(source, alpha).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    areas = stats[:, cv2.CC_STAT_AREA]
    return [labels == label for label in range(1, count) if 12 <= areas[label] <= 2200]


def hook_pixels(image, source):
    h, w = source.shape[:2]
    zone = np.s_[int(.10*h*4):int(.44*h*4), int(.19*w*4):int(.42*w*4)]
    result = np.zeros(image.shape[:2], bool)
    result[zone] = ivory(image[zone][..., :3], image[zone][..., 3])
    return result


def restore_hook(painted, donor, source):
    reference = hook_pixels(donor, source).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(reference)
    if count < 2:
        return painted
    hook = labels == (1 + stats[1:, cv2.CC_STAT_AREA].argmax())
    mask = cv2.dilate(hook.astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    mask = cv2.GaussianBlur(mask, (0, 0), 1.4)
    mask *= (detail.gray(donor) >= detail.gray(painted) - 3)
    mask[hook] = 1
    mask *= painted[..., 3] == 255
    painted[..., :3] = np.rint(painted[..., :3]*(1-mask[..., None]) + donor[..., :3]*mask[..., None])
    return painted


def paint_delta(base, source, rects, sequence, index, motion, supplements):
    h, w = source.shape[:2]
    size = (w*4, h*4)
    rgb, alpha = walk.rgba_sample(source, walk.grids(w, h, 4))
    alpha8 = np.rint(alpha*255).astype(np.uint8)
    assert np.array_equal(base[..., 3], alpha8)
    tone = detail.gray(base)
    fine = detail.blur_inside(tone, alpha, 1.0) - detail.blur_inside(tone, alpha, 3.0)
    narrow = np.clip(fine, -11, 11)*.27
    temporal = np.zeros_like(tone)
    divisor = np.ones_like(tone)
    for j in dict.fromkeys(((index-1)%len(sequence), (index+1)%len(sequence))):
        if (index, j) not in motion or j == index:
            continue
        other, trust = mapped_luma(sequence[j], rects[j], rects[index], motion[index, j], size)
        matched = trust*np.clip(1-abs(other-tone)/29, 0, 1)*(alpha > .99)
        temporal += np.clip(other-tone, -12, 12)*matched
        divisor += matched
    # Small detail and color corrections stay in opaque paint. Reserve the
    # source-pale pixels and brighter highlights for the component gate.
    interior = cv2.erode((alpha > .99).astype(np.float32), np.ones((7, 7), np.uint8))
    safe = interior * ~ivory(rgb, alpha8)
    delta = (narrow + .33*temporal/divisor)*safe
    extras = np.zeros((*alpha.shape, 3), np.float32)
    if supplements:
        tracks = full.selected_tracks(supplements, index, len(sequence), motion, True)
        samples = master_tools.sample_tracks(source, rects[index], tracks)
        for pigment, support, trust, distance in samples:
            fit = support*np.clip((trust-.36)/.64, 0, 1)/(1+distance)**2
            art_luma = detail.gray(pigment)
            art_detail = detail.blur_inside(art_luma, support, 1) - detail.blur_inside(art_luma, support, 3)
            extras += (np.clip(pigment-base[..., :3], -32, 32)*.30
                       + np.clip(art_detail, -15, 15)[..., None]*.32)*fit[..., None]
    return delta[..., None]+extras, rgb, alpha8


def evaluate(images, sources, rects, shape, motion, parts, hook):
    pale = []
    for im, masks in zip(images, parts, strict=True):
        detected = ivory(im[..., :3], im[..., 3])
        pale.append([int(detected[mask].sum()) for mask in masks])
    return {
        "detail_whole": detail.aggregate([detail.measure(im, whole_only=True) for im in images])["whole"],
        "dark_hits": [audit.count_spots(im, src, whole=True) for im, src in zip(images, sources, strict=True)],
        "motion": master_tools.temporal_luma(images, rects, shape, motion, cyclic=(0, len(images)-1) in motion),
        "source_pale_component_response": pale,
        "wing_hook_roi_response": [int(hook_pixels(im, src).sum()) for im, src in zip(images, sources, strict=True)] if hook else [],
    }


def qualify(after, baseline):
    detail_ok = all(.97*old <= new <= 1.10*old
                    for old, new in zip(baseline["detail_whole"], after["detail_whole"], strict=True))
    dark_ok = sum(after["dark_hits"]) <= sum(baseline["dark_hits"])
    motion_ok = (not baseline["motion"] or np.mean(after["motion"]) <= np.mean(baseline["motion"])*1.035)
    pale_ok = all(n >= p*.84 for a, b in zip(after["source_pale_component_response"],
                  baseline["source_pale_component_response"], strict=True) for n, p in zip(a, b, strict=True) if p >= 9)
    hook_ok = all(n >= p*.94 for n, p in zip(after["wing_hook_roi_response"], baseline["wing_hook_roi_response"], strict=True))
    return {"detail": detail_ok, "dark_spots": dark_ok, "motion": bool(motion_ok),
            "pale_parts": pale_ok, "hook_region": hook_ok}


def bake_sequence(job):
    root, output, graphic, frames = job
    cv2.setNumThreads(1)
    root = Path(root)
    output = Path(output)
    _, _, loops, supplemental_board, supplemental_frames = TARGETS[graphic]
    group, direction, _ = key(frames[0])
    selected, previous = guide_paths(root, graphic, frames)
    baseline = [audit.read(folder/row["4x"]["file"]) for folder, row in selected]
    source_dir = root/"source"
    sources, signals, rects = full.place(frames, source_dir)
    solver = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    motion = full.motion_maps(signals, solver, cyclic=group in loops)
    supplements = []
    if group in ((0,) if graphic == "0x003D" else (0, 1)) and direction == 2:
        master_dir = output/"masters"/graphic
        if group == 1:
            mounted_run = master_dir/"run"
            mounted_run.mkdir(exist_ok=True)
            shutil.copyfile(master_dir/f"{supplemental_board}-painted.png", mounted_run/f"{supplemental_board}-painted.png")
            master_dir = mounted_run
        supplements = detail.repaint.make_seeds(master_dir, frames, source_dir,
                                                signals, rects, solver, {supplemental_board: supplemental_frames})
    hook = bool(graphic == "0x003D" and supplements)
    hook_guide = ([audit.read(root/"dragon-walk-board-first-review/frames-4x"/f"frame-{f['frame']:02d}.png")
                  for f in frames] if hook else [])
    inputs = [paint_delta(base, src, rects, baseline, i, motion, supplements)
              for i, (base, src) in enumerate(zip(baseline, sources, strict=True))]
    parts = [pale_clusters(rgb, alpha) for _, rgb, alpha in inputs]
    shape = signals[0].shape
    reference = evaluate(baseline, sources, rects, shape, motion, parts, hook)
    history = []
    chosen = baseline
    strength = 0
    for level in LEVELS:
        candidate = []
        for index, (base, src, (delta, _, alpha)) in enumerate(zip(baseline, sources, inputs, strict=True)):
            rgb = np.rint(np.clip(base[..., :3]+level*delta, 0, 255)).astype(np.uint8)
            rgba = np.dstack((rgb, alpha))
            rgba[alpha == 0, :3] = 0
            guarded = master_tools.guard_new_spots(rgba, base, src, audit.spot_mask(base, src))
            if hook:
                guarded = restore_hook(guarded, hook_guide[index], src)
            candidate.append(guarded)
        metrics = evaluate(candidate, sources, rects, shape, motion, parts, hook)
        checks = qualify(metrics, reference)
        if hook:
            checks["hook_has_visible_ivory"] = min(metrics["wing_hook_roi_response"]) >= 115
        history.append({"strength": level, "checks": checks, "metrics": metrics})
        if all(checks.values()):
            chosen, strength = candidate, level
            break
    results = []
    for frame, src, im, (folder, baseline_row) in zip(frames, sources, chosen, selected, strict=True):
        group, direction, index = key(frame)
        row = {"group": group, "direction": direction, "frame": index, "strength": strength,
               "baseline": folder.name, "prior_masters": previous[key(frame)].get("masters", []),
               "supplemental_frames": list(supplemental_frames) if supplements else []}
        if hook:
            row["hook_paint_reference"] = "dragon-walk-board-first-review"
        image4x = Image.fromarray(im)
        for density, sprite in ((4, image4x), (2, image4x.resize((image4x.width//2, image4x.height//2), Image.Resampling.BOX))):
            path = Path(f"frames-{density}x", f"group-{group:02d}", f"direction-{direction}", f"frame-{index:02d}.png")
            destination = output/path
            destination.parent.mkdir(parents=True, exist_ok=True)
            variant = f"{density}x"
            pixels = np.array(sprite)
            pixels[pixels[..., 3] == 0, :3] = 0
            row[variant] = full.save_frame(frame, path, density, pixels, src, 0)
            del row[variant]["meanMasterWeight"]
            if strength == 0:
                shutil.copyfile(folder/baseline_row[variant]["file"], destination)
            else:
                if np.array_equal(im, baseline[index]):
                    # Record byte-invariant frames independently from the action decision.
                    row["color_unchanged"] = True
                Image.fromarray(pixels).save(destination, compress_level=3)
        results.append(row)
    return results, {"group": group, "direction": direction, "strength": strength, "frame_count": len(results),
                     "baseline": reference, "attempts": history}


def run(root, package, hues, workers):
    target_file = root/"source/source-manifest.json"
    source = json.loads(target_file.read_text())
    index = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for graphic in TARGETS:
            label, action_names, _, _, _ = TARGETS[graphic]
            guide = root/label
            old = {key(f): f for f in json.loads((guide/"manifest.json").read_text())["frames"]}
            target = next(t for t in source["targets"] if t["graphic"] == graphic)
            output = package/graphic
            groups = defaultdict(list)
            for row in target["frames"]:
                groups[key(row)[:2]].append(row)
            assert list(old) == [key(row) for row in target["frames"]]
            rows, results = [], []
            jobs = [(root, output, graphic, group) for group in groups.values()]
            for sequence, report in pool.map(bake_sequence, jobs):
                rows.extend(sequence)
                results.append(report)
            assert [key(f) for f in rows] == [key(f) for f in target["frames"]]
            sequences = []
            images = {key(f): f for f in rows}
            for (group, direction), frames in groups.items():
                review = []
                for f in frames:
                    review.append({"frame": f["frame"], "center": [f["centerX"], f["centerY"]],
                                   "size": [f["width"], f["height"]],
                                   "images": [os.path.relpath(root/"source"/f["file"], output),
                                              os.path.relpath(guide/old[key(f)]["2x"]["file"], output),
                                              images[key(f)]["2x"]["file"]]})
                sequences.append({"group": group, "name": action_names[group], "direction": direction, "frames": review})
            detail.write_data(output/"manifest.json", {"graphic": graphic, "assetVersion": VERSION,
                              "runtimeImported": False, "frameCount": len(rows), "frames": rows})
            detail.write_data(output/"audit.json", {"graphics": graphic, "levels": LEVELS, "sequences": results})
            reps = {(s["group"], 2): f"action-{s['group']:02d}-side" for s in sequences if s["direction"] == 2}
            viewer.write_previews(output, sequences, hues, title=f"{graphic} 全动作对照",
                                  representatives=reps, gif_hue=False, baseline_label="Previous v4",
                                  baseline_page_label="上一版 v4")
            index.append({"graphic": graphic, "frames": len(rows), "sequences": len(results),
                          "generated": sum(r["frame_count"] for r in results if r["strength"]),
                          "fallback": sum(r["frame_count"] for r in results if not r["strength"])})
            print(index[-1], flush=True)
    detail.write_data(package/"manifest.json", {"assetVersion": VERSION, "targets": index, "runtimeImported": False})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("hues", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    run(args.workspace, args.output, args.hues, args.workers)
