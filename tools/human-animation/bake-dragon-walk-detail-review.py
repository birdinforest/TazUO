"""Preserve the earlier repaint's detail while repairing confirmed skin defects."""

import argparse
from importlib import import_module
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


repaint = import_module("bake-dragon-walk-repaint")
audit = import_module("check-dragon-walk-scales")
full = repaint.full
walk = repaint.walk
GAINS = (0, .28, .52)
ZONES = {
    "head_mouth": (0, .20, .27, .44),
    "neck": (.04, .37, .265, .68),
    "trunk_muscles": (.20, .57, .64, .78),
    "legs_claws": (.07, .71, .68, 1),
    "wings_tail": (.265, 0, 1, .57),
    "tail_tip": (.75, .72, 1, 1),
}


def gray(array):
    return array[..., :3].astype(np.float32) @ np.array([.54, .33, .13], np.float32)


def blur_inside(values, alpha, radius):
    coverage = cv2.GaussianBlur(alpha, (0, 0), radius)
    return cv2.GaussianBlur(values*alpha, (0, 0), radius) / np.maximum(coverage, .001)


def local_defects(previous, repaired, source):
    red, green, blue, alpha = np.moveaxis(previous.astype(np.float32), 2, 0)
    sr, sg, sb, _ = np.moveaxis(cv2.resize(source, previous.shape[1::-1]).astype(np.float32), 2, 0)
    opaque = (alpha == 255).astype(np.uint8)
    skin = (sr > 67) & (sg < .55*sr) & (sb < .43*sr) & (cv2.erode(opaque, np.ones((5, 5), np.uint8)) > 0)
    ratio = np.clip((green+blue)*127.5/np.maximum(red, 1), 0, 255).astype(np.uint8)
    red_mid = cv2.medianBlur(previous[..., 0].copy(), 25).astype(np.float32)
    ratio_mid = cv2.medianBlur(ratio, 25).astype(np.float32)
    cool = ratio.astype(np.float32) - ratio_mid
    brightened = repaired[..., 0].astype(np.float32) - red
    seeds = (cool >= 8) & (red_mid-red >= 14) & (brightened >= 12) & skin
    # Expand only confirmed defects and softly rejoin the earlier paint.
    radius = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    supported = cv2.dilate(seeds.astype(np.uint8), radius).astype(np.float32)
    mask = cv2.GaussianBlur(supported, (0, 0), .9) * skin * .72
    # The source places the eye, teeth and mouth seam close to red scales.
    # Keep more of the earlier structure there when both passes disagree.
    h, w = skin.shape
    yy, xx = np.ogrid[:h, :w]
    face = np.clip((.22*w-xx)/(.06*w), 0, 1) * np.clip((.46*h-yy)/(.07*h), 0, 1)
    mask *= 1-.8*face
    corrected = previous[..., :3]*(1-mask[..., None]) + repaired[..., :3]*mask[..., None]
    return corrected, mask


def projected_detail(source, rect, tracks):
    x, y, w, h = rect
    coords = walk.grids(w, h, 4)
    rgb, alpha = walk.rgba_sample(source, coords)
    source_wing = np.clip((rgb[..., 1]-.33*rgb[..., 0]-3)/30, 0, 1)
    numerator = np.zeros_like(alpha)
    denominator = np.zeros_like(alpha)
    for anchor, lookup, confidence, distance in tracks:
        zone = np.s_[y:y+h, x:x+w]
        uv = walk.remap(lookup[zone], coords, border=cv2.BORDER_REPLICATE)
        pigment = walk.remap(anchor.pixels, uv, border=cv2.BORDER_REPLICATE)
        support = walk.remap(anchor.support, uv)
        registration = cv2.resize(confidence[zone], (w*4, h*4))
        pigment_wing = np.clip((pigment[..., 1]-.33*pigment[..., 0]-3)/30, 0, 1)
        # Read the detail at the registered pose, but reject uncertain
        # correspondence, matte, and abrupt skin-to-wing mismatches.
        supported = (support > .99) & (alpha > .98)
        supported &= abs(source_wing-pigment_wing) < .34
        supported &= (pigment[..., 2] < .51*pigment[..., 0])
        soft = cv2.GaussianBlur(cv2.erode(supported.astype(np.float32), np.ones((7, 7), np.uint8)), (0, 0), 1.1)
        tone = gray(pigment)
        detail = blur_inside(tone, soft, 1.05) - blur_inside(tone, soft, 3.6)
        contribution = soft * np.clip((registration-.34)/.66, 0, 1) / (1+distance)**2
        numerator += np.clip(detail, -12, 12)*contribution
        denominator += contribution
    return numerator/np.maximum(denominator, 1)


def candidate(previous, repaired, source, detail, gain):
    rgb, mask = local_defects(previous, repaired, source)
    rgb += (gain * detail * (1-mask*.7))[..., None]
    pixels = np.dstack((np.rint(np.clip(rgb, 0, 255)).astype(np.uint8), previous[..., 3]))
    pixels[pixels[..., 3] == 0, :3] = 0
    return repaint.finish_scale_pixels(pixels, source)


def measure(image, *, whole_only=False):
    h, w = image.shape[:2]
    a = image[..., 3].astype(np.float32)/255
    tone = gray(image)
    valid = cv2.erode((a > .99).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    fine = abs(blur_inside(tone, a, .85) - blur_inside(tone, a, 3.0))
    form = abs(blur_inside(tone, a, 3.0) - blur_inside(tone, a, 8.0))
    result = {}
    regions = {"whole": (0, 0, 1, 1)}
    if not whole_only:
        regions.update(ZONES)
    for name, (left, top, right, bottom) in regions.items():
        zone = np.s_[int(top*h):int(bottom*h), int(left*w):int(right*w)]
        result[name] = [float(metric[zone][valid[zone]].mean()) for metric in (fine, form)]
    return result


def aggregate(metrics):
    return {key: np.mean([f[key] for f in metrics], axis=0).round(4).tolist()
            for key in metrics[0]}


def previews(output, sources, rects, poses, shape, hues,
             labels=("Source MUL", "Earlier .2", "Spot repair .3", "Detail repair .4")):
    h, w = shape
    for scale in (1, 2):
        for hue in (False, True) if scale == 1 else (False,):
            rendered = []
            for index, (src, rect, row) in enumerate(zip(sources, rects, poses, strict=True)):
                x, y, width, height = rect
                sheet = Image.new("RGBA", (4*w*scale, h*scale+34), "#252f3a")
                draw = ImageDraw.Draw(sheet)
                for col, (label, rgba) in enumerate(zip(labels, (src, *row), strict=True)):
                    sprite = Image.fromarray(rgba)
                    if hue:
                        sprite = walk.game_hue(sprite, hues)
                    sprite = sprite.resize((width*scale, height*scale), Image.Resampling.BOX)
                    sheet.alpha_composite(sprite, (col*w*scale + x*scale, y*scale+18))
                    draw.text((col*w*scale+8, 5), label, fill="white")
                draw.text((8, h*scale+18), f"Frame {index:02d}  |  {scale}x review zoom"
                          + ("  |  Hue 2944" if hue else ""), fill="white")
                rendered.append(sheet.convert("RGB"))
                if index == 5 and scale == 2:
                    rendered[-1].save(output/"frame-05-full-comparison.png")
            name = "walk-game-size-hue-2944" if hue else "walk-game-size" if scale == 1 else "walk-enlarged"
            rendered[0].save(output/f"{name}.gif", save_all=True, append_images=rendered[1:],
                             duration=100, loop=0, optimize=False)


def bake(root, output, hues):
    cv2.setNumThreads(1)
    source_dir = root/"source"
    source_manifest = json.loads((source_dir/"source-manifest.json").read_text())
    frames = [f for t in source_manifest["targets"] if t["graphic"] == "0x003D"
              for f in t["frames"] if (f["group"], f["direction"]) == (0, 2)]
    sources, signals, rects = full.place(frames, source_dir)
    earlier = root/"dragon-walk-repaint-clean-review"
    clean = root/"dragon-walk-scale-review"
    solver = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    seeds = repaint.make_seeds(output/"masters", frames, source_dir, signals, rects, solver)
    motion = full.motion_maps(signals, solver, cyclic=True)
    inputs = {".2": [], ".3": [], **{str(gain): [] for gain in GAINS}}
    records = {key: [] for key in inputs}
    counts = {key: [] for key in inputs}
    whole_counts = {key: [] for key in inputs}
    for i, (source, rect) in enumerate(zip(sources, rects, strict=True)):
        a, b = [audit.read(folder/"frames-4x"/f"frame-{i:02d}.png") for folder in (earlier, clean)]
        assert np.array_equal(a[..., 3], b[..., 3])
        detail = projected_detail(source, rect, full.selected_tracks(seeds, i, len(frames), motion, True))
        pairs = {".2": a, ".3": b, **{str(gain): candidate(a, b, source, detail, gain) for gain in GAINS}}
        for key, image in pairs.items():
            inputs[key].append(image)
            records[key].append(measure(image))
            counts[key].append(audit.count_spots(image, source))
            whole_counts[key].append(audit.count_spots(image, source, whole=True))

    summary = {key: aggregate(value) for key, value in records.items()}
    baseline = summary[".2"]
    eligible = [str(gain) for gain in GAINS if not any(counts[str(gain)])
                and all(new <= old for new, old in zip(whole_counts[str(gain)], whole_counts[".2"], strict=True))
                and all(.97 <= summary[str(gain)][zone][band] / baseline[zone][band] <= 1.08
                        for zone in baseline for band in (0, 1))]
    if not eligible:
        raise ValueError(f"No candidate meets detail and spot gates: {summary}; {counts}")
    winner = max(eligible, key=lambda key: summary[key]["whole"][0])
    frames_out = []
    for i, (frame, source, image) in enumerate(zip(frames, sources, inputs[winner], strict=True)):
        original_image = Image.fromarray(image)
        row = {key: frame[key] for key in ("group", "direction", "frame")}
        for density, sprite in ((4, original_image), (2, original_image.resize(
                (original_image.width//2, original_image.height//2), Image.Resampling.BOX))):
            path = Path(f"frames-{density}x", f"frame-{i:02d}.png")
            (output/path).parent.mkdir(parents=True, exist_ok=True)
            rgba = np.asarray(sprite)
            previous = audit.read(earlier/path)
            assert np.array_equal(rgba[..., 3], previous[..., 3])
            row[f"{density}x"] = full.save_frame(frame, path, density, rgba, source, 0)
            del row[f"{density}x"]["meanMasterWeight"]
            sprite.save(output/path)
        frames_out.append(row)
    write_data(output/"manifest.json", {"graphic": "0x003D", "assetVersion": "5.0.0-walk-review.4",
               "runtimeImported": False, "frames": frames_out})
    write_data(output/"detail-audit.json", {"selected_gain": float(winner), "bands": ["fine", "form"],
               "near_leg_spot_pixels_by_frame": counts, "whole_red_skin_spot_pixels_by_frame": whole_counts,
               "mean_4x_detail": summary, "per_frame_4x_detail": records})
    previews(output, sources, rects, list(zip(inputs[".2"], inputs[".3"], inputs[winner], strict=True)),
             signals[0].shape, hues.read_bytes())
    print("Selected gain", winner, "and aggregate detail", summary[winner])


def write_data(path, data):
    path.write_text(json.dumps(data, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("hues", type=Path)
    args = parser.parse_args()
    bake(args.workspace, args.output, args.hues)
