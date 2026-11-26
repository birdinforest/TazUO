"""Build and compare several weights for pose-specific and neighboring dragon masters."""

import argparse
from dataclasses import asdict, dataclass
from importlib import import_module
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


detail = import_module("bake-dragon-walk-detail-review")
repaint, full, walk, audit = detail.repaint, detail.full, detail.walk, detail.audit
BOARDS = {"contacts": (0, 4, 5, 9), "passing": (1, 3, 6, 8)}


@dataclass(frozen=True)
class Mix:
    own: float
    neighbor: float
    fine: float
    form: float
    color: float
    confidence: float


MIXES = {
    "neighbors": Mix(0, .5, .46, .18, .05, .44),
    "conservative": Mix(.70, .15, .44, .16, .05, .48),
    "balanced": Mix(.58, .21, .74, .34, .10, .42),
    "strong": Mix(.76, .12, .96, .48, .15, .41),
}
DETAIL_BOUNDS = (.97, 1.12)
MAX_TEMPORAL_RATIO = 1.04


def neighboring_tracks(seeds, index, motion):
    count = len(seeds)
    left = full.track_to(seeds[(index-1) % count], index, 1, count, motion, True)
    own = full.track_to(seeds[index], index, 1, count, motion, True)
    right = full.track_to(seeds[(index+1) % count], index, -1, count, motion, True)
    return left, own, right


def material(rgb):
    return np.clip((rgb[..., 1]-.33*rgb[..., 0]-3)/30, 0, 1)


def sample_tracks(source, rect, tracks):
    x, y, w, h = rect
    coords = walk.grids(w, h, 4)
    zone = np.s_[y:y+h, x:x+w]
    rgb, alpha = walk.rgba_sample(source, coords)
    body = material(rgb)
    sampled = []
    for anchor, lookup, confidence, distance in tracks:
        uv = walk.remap(lookup[zone], coords, border=cv2.BORDER_REPLICATE)
        pigment = walk.remap(anchor.pixels, uv, border=cv2.BORDER_REPLICATE)
        support = walk.remap(anchor.support, uv)
        registration = cv2.resize(confidence[zone], (w*4, h*4))
        valid = (support > .99) & (alpha > .99)
        valid &= abs(body-material(pigment)) < .32
        # Prevent a matte or misregistered ivory tip from becoming a spot
        # on red skin. A naturally pale source region can keep pale detail.
        valid &= (pigment[..., 2] < .51*pigment[..., 0]) | (rgb[..., 2] > .48*rgb[..., 0])
        soft = cv2.GaussianBlur(cv2.erode(valid.astype(np.float32), np.ones((7, 7), np.uint8)), (0, 0), 1.25)
        sampled.append((pigment, soft, registration, distance))
    return sampled


def combine(base, source, samples, mix):
    weight_total = np.zeros(base.shape[:2], np.float32)
    mean_rgb = np.zeros(base.shape, np.float32)[..., :3]
    fine = np.zeros_like(weight_total)
    form = np.zeros_like(weight_total)
    for (pigment, soft, confidence, distance), phase_weight in zip(
            samples, (mix.neighbor, mix.own, mix.neighbor), strict=True):
        trust = np.clip((confidence-mix.confidence)/(1-mix.confidence), 0, 1)
        weight = soft*trust*phase_weight/(1+.45*distance)
        tone = detail.gray(pigment)
        narrow = detail.blur_inside(tone, soft, .9) - detail.blur_inside(tone, soft, 2.9)
        broad = detail.blur_inside(tone, soft, 2.9) - detail.blur_inside(tone, soft, 6.7)
        fine += np.clip(narrow, -16, 16)*weight
        form += np.clip(broad, -19, 19)*weight
        mean_rgb += pigment*weight[..., None]
        weight_total += weight
    base_rgb = base[..., :3].astype(np.float32)
    # Compare the inherited surface with the aligned paintings. Scale color
    # transfer down where a neighbor is occluded or the registration is weak.
    color_delta = np.clip(mean_rgb - base_rgb*weight_total[..., None], -22*weight_total[..., None],
                          22*weight_total[..., None])
    tone_delta = (mix.fine*fine + mix.form*form)[..., None]
    pixels = np.dstack((np.rint(np.clip(base_rgb + tone_delta + mix.color*color_delta, 0, 255)).astype(np.uint8),
                       base[..., 3]))
    return repaint.finish_scale_pixels(pixels, source)


def guard_new_spots(pixels, base, source, original_spots):
    repaired = pixels.copy()
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    for _ in range(3):
        new = audit.spot_mask(repaired, source) & ~original_spots
        if not new.any():
            break
        mask = cv2.GaussianBlur(cv2.dilate(new.astype(np.float32), kernel), (0, 0), .8)
        mask[new] = 1
        repaired[..., :3] = np.rint(repaired[..., :3]*(1-mask[..., None]) + base[..., :3]*mask[..., None])
    return repaired


def compare_to_masters(image, samples):
    """High-confidence local detail error against the aligned current pose."""
    pigment, support, confidence, _ = samples[1]
    mask = (support > .97) & (confidence > .6)
    if not mask.any():
        raise ValueError("No confidently registered pixels for the current master")
    a, b = detail.gray(image), detail.gray(pigment)
    def band(tone):
        return cv2.GaussianBlur(tone, (0, 0), .9) - cv2.GaussianBlur(tone, (0, 0), 4)
    return round(float(abs(band(a)-band(b))[mask].mean()), 5)

def temporal_luma(images, rects, shape, motion, *, cyclic=True):
    canvases = []
    for im, (x, y, w, h) in zip(images, rects, strict=True):
        a = np.zeros((*shape, 2), np.float32)
        tile = np.dstack((detail.gray(im), im[..., 3]))
        tile = cv2.resize(tile, (w, h), interpolation=cv2.INTER_AREA)
        a[y:y+h, x:x+w] = tile
        canvases.append(a)
    scores = []
    for i, current in enumerate(canvases):
        if i == 0 and not cyclic:
            continue
        prior = (i-1) % len(canvases)
        coords, trust = motion[i, prior]
        previous = walk.remap(canvases[prior], coords)
        mask = (current[..., 1] > 245) & (previous[..., 1] > 245) & (trust > .55)
        scores.append(round(float(abs(current[..., 0]-previous[..., 0])[mask].mean()), 4))
    return scores


def evaluate(variants, sources, rects, shape, motion):
    summary = {}
    for name, images in variants.items():
        metrics = [detail.measure(im) for im in images]
        summary[name] = {
            "regions_mean": detail.aggregate(metrics),
            "regions_by_frame": metrics,
            "near_leg_by_frame": [audit.count_spots(im, src) for im, src in zip(images, sources, strict=True)],
            "whole_red_skin_by_frame": [audit.count_spots(im, src, whole=True) for im, src in zip(images, sources, strict=True)],
            "aligned_game_size_luma_transitions": temporal_luma(images, rects, shape, motion),
        }
    baseline = summary[".4"]
    for name, data in summary.items():
        if name == ".4":
            continue
        ratios = {zone: (np.array(values)/baseline["regions_mean"][zone]).round(5).tolist()
                  for zone, values in data["regions_mean"].items()}
        temporal = (np.mean(data["aligned_game_size_luma_transitions"])
                    / np.mean(baseline["aligned_game_size_luma_transitions"]))
        data["detail_ratios_against_4"] = ratios
        data["temporal_mean_ratio_against_4"] = round(float(temporal), 5)
        data["passes"] = (not any(data["near_leg_by_frame"])
                          and sum(data["whole_red_skin_by_frame"]) <= sum(baseline["whole_red_skin_by_frame"])
                          and temporal <= MAX_TEMPORAL_RATIO
                          and all(DETAIL_BOUNDS[0] <= value <= DETAIL_BOUNDS[1]
                                  for pair in ratios.values() for value in pair))
    return summary


def bake(root, output, hues):
    cv2.setNumThreads(1)
    original = root/"source"
    manifest = json.loads((original/"source-manifest.json").read_text())
    frames = [f for t in manifest["targets"] if t["graphic"] == "0x003D"
              for f in t["frames"] if (f["group"], f["direction"]) == (0, 2)]
    assert [f["frame"] for f in frames] == list(range(10))
    sources, signals, rects = full.place(frames, original)
    solver = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    new_seeds = repaint.make_seeds(output/"masters", frames, original, signals, rects, solver, BOARDS)
    older = repaint.make_seeds(output/"masters/archive", frames, original, signals, rects, solver,
                               {"key-poses": (0, 2, 5, 7)})
    seeds = sorted(new_seeds + [s for s in older if s[0] in (2, 7)])
    assert [s[0] for s in seeds] == list(range(10))
    motion = full.motion_maps(signals, solver, cyclic=True)
    comparison = {name: [] for name in (".4", *MIXES)}
    unguarded = {name: [] for name in comparison}
    master_error = {name: [] for name in comparison}
    previous = root/"dragon-walk-detail-review"
    for i, (source, rect) in enumerate(zip(sources, rects, strict=True)):
        base = audit.read(previous/"frames-4x"/f"frame-{i:02d}.png")
        samples = sample_tracks(source, rect, neighboring_tracks(seeds, i, motion))
        comparison[".4"].append(base)
        unguarded[".4"].append(base)
        master_error[".4"].append(compare_to_masters(base, samples))
        original_spots = audit.spot_mask(base, source)
        for name, mix in MIXES.items():
            painted = combine(base, source, samples, mix)
            unguarded[name].append(painted)
            repaired = guard_new_spots(painted, base, source, original_spots)
            comparison[name].append(repaired)
            master_error[name].append(compare_to_masters(repaired, samples))
    initial = evaluate(unguarded, sources, rects, signals[0].shape, motion)
    summary = evaluate(comparison, sources, rects, signals[0].shape, motion)
    for name, row in summary.items():
        row["master_detail_error_by_frame"] = master_error[name]
        row["master_detail_error_mean"] = round(float(np.mean(master_error[name])), 5)
    eligible = [name for name in MIXES if summary[name]["passes"]]
    winner = min(eligible, key=lambda name: (summary[name]["master_detail_error_mean"],
                 -summary[name]["regions_mean"]["whole"][0])) if eligible else None
    detail.write_data(output/"detail-audit.json", {
        "selected": winner, "mixes": {name: asdict(mix) for name, mix in MIXES.items()},
        "regional_ratio_bounds": DETAIL_BOUNDS, "max_temporal_ratio": MAX_TEMPORAL_RATIO,
        "spot_guard": {"iterations": 3, "dilation": 5, "feather_sigma": .8},
        "initial_unguarded_results": initial, "results": summary,
    })
    if winner is None:
        raise ValueError("No new candidate meets all regression checks")
    records = []
    chosen = comparison[winner]
    for i, (frame, source, rgba) in enumerate(zip(frames, sources, chosen, strict=True)):
        entry = {key: frame[key] for key in ("group", "direction", "frame")}
        entry["master_frames_left_own_right"] = [(i-1)%10, i, (i+1)%10]
        master = Image.fromarray(rgba)
        for density, sprite in ((4, master), (2, master.resize((master.width//2, master.height//2), Image.Resampling.BOX))):
            path = Path(f"frames-{density}x", f"frame-{i:02d}.png")
            pixels = np.asarray(sprite)
            assert np.array_equal(pixels[..., 3], audit.read(previous/path)[..., 3])
            entry[f"{density}x"] = full.save_frame(frame, path, density, pixels, source, 0)
            del entry[f"{density}x"]["meanMasterWeight"]
            (output/path).parent.mkdir(parents=True, exist_ok=True)
            sprite.save(output/path)
        records.append(entry)
    detail.write_data(output/"manifest.json", {"graphic": "0x003D", "assetVersion": "5.0.0-walk-review.5",
                      "runtimeImported": False, "selected": winner, "frames": records})
    earlier = [audit.read(root/"dragon-walk-repaint-clean-review/frames-4x"/f"frame-{i:02d}.png") for i in range(10)]
    detail.previews(output, sources, rects, list(zip(earlier, comparison[".4"], chosen, strict=True)),
                    signals[0].shape, hues.read_bytes(), ("Source MUL", "Earlier .2", "Detail repair .4", "Adjacent masters .5"))
    print("Selected", winner)
    for name, row in summary.items():
        print(name, row["regions_mean"]["whole"], sum(row["whole_red_skin_by_frame"]),
              row.get("temporal_mean_ratio_against_4"), row["master_detail_error_mean"], row.get("passes"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("hues", type=Path)
    args = parser.parse_args()
    bake(args.workspace, args.output, args.hues)
