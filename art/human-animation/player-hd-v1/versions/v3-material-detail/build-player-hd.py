"""Bake shared material masters into the original animation poses at 2x density."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from skara_detail import LUMA, cells, fibres, unit


DENSITY = 2
CYCLES = {
    "high": {0, 19},
    "low": {0, 1},
    "people": {0, 1, 2, 3, 15, 23, 24},
}
MATERIALS = {
    "dragon-unmounted": 0,
    "dragon-mounted": 0,
    "player-male": 1,
    "dragon-robe": 2,
    "leather-cap": 3,
    "katana": 4,
    "scaled-gorget": 5,
}


def remap(image, coordinates, border=cv2.BORDER_CONSTANT):
    return cv2.remap(image, coordinates, None, cv2.INTER_LINEAR, borderMode=border)


def normalize_band(band):
    return np.clip(band / max(float(band.std()) * 2.1, .35), -1, 1)


def prepare_swatches(path):
    with Image.open(path) as image:
        atlas = np.asarray(image.convert("L"), np.float32)
    h, w = atlas.shape
    swatches = []
    fine_detail = []
    for row, col in ((0, 0), (0, 1), (1, 0), (1, 1)):
        crop = atlas[row * h // 2 + 24:(row + 1) * h // 2 - 24,
                     col * w // 2 + 24:(col + 1) * w // 2 - 24]
        tile = cv2.resize(crop, (192, 192), interpolation=cv2.INTER_AREA)
        tile -= cv2.GaussianBlur(tile, (0, 0), 10)
        swatches.append(np.clip(tile / max(float(tile.std()), 1) / 2.3, -1, 1))
        # Keep the master at twice the previous sampling density. Extract
        # fine grooves and a directional bevel from the same surface, so the
        # highlights and recesses align with the larger marks.
        fine = cv2.resize(crop, (384, 384), interpolation=cv2.INTER_AREA)
        soft = cv2.GaussianBlur(fine, (0, 0), 1.6)
        groove = soft - cv2.GaussianBlur(soft, (0, 0), 5.6)
        slope_x = cv2.Sobel(soft, cv2.CV_32F, 1, 0, scale=.125)
        slope_y = cv2.Sobel(soft, cv2.CV_32F, 0, 1, scale=.125)
        bevel = .65 * slope_x + .76 * slope_y
        fine_detail.append(np.stack((normalize_band(groove), normalize_band(bevel)), axis=-1))
    return swatches, fine_detail


def motion_image(rgba):
    # Visible pigment plus silhouette makes the masked flow use both interior
    # folds and limb edges. The crop is registered to the animation foot point.
    gray = rgba[:, :, :3] @ LUMA
    return np.rint((gray * .72 + 68) * (rgba[:, :, 3] / 255)).astype(np.uint8)


def trace(current, previous, previous_uv, previous_weight, grid):
    def flow(a, b):
        return cv2.calcOpticalFlowFarneback(a, b, None, .5, 3, 15, 4, 5, 1.1, 0)

    back = flow(current, previous)
    prev_xy = grid + back
    reverse = remap(flow(previous, current), prev_xy)
    cycle_error = np.linalg.norm(back + reverse, axis=2)
    signal_error = abs(current.astype(np.float32) - remap(previous, prev_xy))
    confidence = unit(1 - cycle_error / 2.25) * unit(1 - signal_error / 85)
    confidence *= (remap(previous, prev_xy) > 25) & (current > 25)
    weight = confidence * (.55 + .45 * remap(previous_weight, prev_xy))
    inherited = remap(previous_uv, prev_xy, cv2.BORDER_REPLICATE)
    # Restart coordinates only where correspondence fails. The material
    # amplitude drops there until the newly revealed area can be tracked.
    return np.where((weight > .13)[..., None], inherited, grid), weight


def sequence_uv(registered, grid, cyclic):
    gray = [motion_image(frame) for frame in registered]
    certainty = np.ones(grid.shape[:2], np.float32)
    forward = [(grid, certainty)]
    for i in range(1, len(gray)):
        forward.append(trace(gray[i], gray[i - 1], *forward[-1], grid))
    reverse = {}
    if cyclic and len(gray) > 2:
        pose, uv, weight = gray[0], grid, certainty
        for i in range(len(gray) - 1, 0, -1):
            uv, weight = trace(gray[i], pose, uv, weight, grid)
            reverse[i] = (uv, weight)
            pose = gray[i]
    return forward, reverse


def texture(swatches, index, x, y, scale_x, scale_y):
    tile = swatches[index]
    # Mirrored repeat keeps the swatch continuous at tile seams.
    coords = np.stack((x * scale_x + 35, y * scale_y + 48), axis=-1)
    return remap(tile, coords.astype(np.float32), cv2.BORDER_REFLECT)


def microtexture(tiles, index, x, y, scale_x, scale_y):
    # Sample the same part of the atlas as the broader material layer.
    coords = np.stack((x * scale_x + 35, y * scale_y + 48), axis=-1) * 2 + .5
    return np.moveaxis(remap(tiles[index], coords, cv2.BORDER_REFLECT), 2, 0)


def relief(rgb, coords, material, swatches, fine_detail):
    x, y = np.moveaxis(coords, 2, 0)
    r, g, b = np.moveaxis(rgb, 2, 0)
    luma = rgb @ LUMA
    if material == 0:
        membrane = unit((g - 61) / 35) * unit((g - b - 12) / 40)
        scales = 28 * texture(swatches, 0, x, y, 3.2, 3.5)
        scales += 12 * cells((x + .35 * y) / 3.8, y / 3.25, 53)
        wing = 16 * texture(swatches, 1, x, y, 2.1, 1.55)
        wing += 5 * fibres((x + y * .34) * .55, y * .31)
        seams, rims = microtexture(fine_detail, 0, x, y, 3.2, 3.5)
        veins, folds = microtexture(fine_detail, 1, x, y, 2.1, 1.55)
        scales_fine = (16 * seams + 16 * rims) * unit((r - 32) / 67)
        wing_fine = (12 * veins + 9 * folds) * unit((g - 47) / 63)
        return (scales * (1 - membrane) + wing * membrane,
                scales_fine * (1 - membrane) + wing_fine * membrane)
    if material == 1:
        hair = unit((47 - luma) / 23)
        grain, crease = microtexture(fine_detail, 3, x, y, 4, 3)
        return (7 * texture(swatches, 3, x, y, 4, 3) + hair * 6 * fibres(x * .8, y * .4),
                6 * grain + 4 * crease + 6 * hair * fibres((x + .15 * y) * .85, y * .22))
    if material == 2:
        threads, weave = microtexture(fine_detail, 2, x, y, 4.2, 4.8)
        return (17 * texture(swatches, 2, x, y, 4.2, 4.8) + 9 * fibres((x + .25*y) * .65, y * .6),
                19 * threads + 9 * weave)
    if material == 3:
        pores, creases = microtexture(fine_detail, 3, x, y, 4.2, 4.5)
        return (17 * texture(swatches, 3, x, y, 4.2, 4.5) + 7 * cells(x / 2.5, y / 3, 91),
                12 * pores + 18 * creases)
    if material == 4:
        steel = unit((luma - 55) / 95) * (1 - unit((r - b) / 53))
        wrap = fibres((y - x * .19) * 1.05, x * .44)
        return (6 * fibres((x + .24*y) * .9, y * .62) * (1 - steel),
                17 * wrap * unit((r - b - 10) / 42) * (1 - steel))
    seams, bevel = microtexture(fine_detail, 0, x, y, 4, 4)
    return 12 * texture(swatches, 0, x, y, 4, 4), 19 * seams + 17 * bevel


def enhance(rgba, rect, forward, reverse, fraction, material, masters):
    x, y, w, h = rect
    source = rgba[y:y+h, x:x+w]
    if not source[:, :, 3].any():
        return Image.new("RGBA", (w * DENSITY, h * DENSITY))

    # Filter coverage and associated color together. The positive, compact
    # alpha kernel cannot ring outside the immediate original silhouette.
    size = (w * DENSITY, h * DENSITY)
    alpha = source[:, :, 3].astype(np.float32) / 255
    coverage = cv2.resize(alpha, size, interpolation=cv2.INTER_LINEAR)
    source_color = source[:, :, :3] * alpha[..., None]
    associated = cv2.resize(source_color, size, interpolation=cv2.INTER_LINEAR)
    rgb = associated / np.maximum(coverage[..., None], .0001)
    silhouette = (coverage >= .98).astype(np.uint8)
    interior = unit(cv2.distanceTransform(np.pad(silhouette, 1), cv2.DIST_L2, 3)[1:-1, 1:-1] / 3)
    # Recover painted interior lines with a sharper filter. Keep the compact
    # positive kernel for coverage and all samples that touch the silhouette.
    cubic = cv2.resize(source_color, size, interpolation=cv2.INTER_CUBIC)
    high_alpha = cv2.resize(alpha, size, interpolation=cv2.INTER_CUBIC)
    cubic /= np.maximum(high_alpha[..., None], .1)
    rgb += np.clip(cubic - rgb, -15, 15) * interior[..., None]
    if material == 5:
        luma = rgb @ LUMA
        rgb = np.stack((luma * .84 + 24, luma * .9 + 27, luma + 33), axis=-1)

    # Restore the contrast of the source's major folds/ridges at 2x. The
    # normalized blur ignores empty pixels and the interior mask keeps the
    # new highlights away from the outer contour.
    luma = rgb @ LUMA
    blurred_alpha = cv2.GaussianBlur(coverage, (0, 0), 2.5)
    soft_luma = cv2.GaussianBlur(luma * coverage, (0, 0), 2.5) / np.maximum(blurred_alpha, .001)
    # The sword's narrow blade has no room for surface noise. Reinforce its
    # existing lit face down to the source coverage instead.
    form = np.clip((luma - soft_luma) * (.70 if material == 4 else .47), -17, 17)
    if material == 4:
        form += unit((luma - 55) / 110) * 14

    def detail(track):
        uv, weight = track
        mapped = cv2.resize(uv[y:y+h, x:x+w], size, interpolation=cv2.INTER_LINEAR)
        trust = cv2.resize(weight[y:y+h, x:x+w], size, interpolation=cv2.INTER_LINEAR)
        # cv2 clamps the outermost subpixels during resize. Away from an
        # occlusion the coordinate field is sampled at subpixel positions.
        pigment, grain = relief(rgb, mapped, material, *masters)
        # The smallest marks fade sooner when a surface is newly exposed.
        return pigment * (.25 + .75 * trust), grain * (.12 + .88 * trust ** 1.6)

    pigment, grain = detail(forward)
    if reverse is not None:
        # Fade between estimates in pigment space to avoid interpolating
        # unrelated texture coordinates. Each end approaches the same master.
        mix = fraction * fraction * (3 - 2 * fraction)
        reverse_pigment, reverse_grain = detail(reverse)
        pigment = pigment * (1 - mix) + reverse_pigment * mix
        grain = grain * (1 - mix) + reverse_grain * mix
    pigment *= interior * unit((luma - 15) / 42)
    change = pigment + form * (coverage ** 3 if material == 4 else interior)
    # Deepen creases and restore lit facets on the existing forms. The new
    # pass changes only fully covered pixels, including on the thin sword.
    wide_alpha = cv2.GaussianBlur(coverage, (0, 0), 5.5)
    local_form = cv2.GaussianBlur(luma * coverage, (0, 0), 5.5) / np.maximum(wide_alpha, .001)
    shape = np.clip((soft_luma - local_form) * .66 + (luma - soft_luma) * .18, -14, 14)
    if material == 4:
        bright_steel = unit((luma - 66) / 102) * (1 - unit((rgb[:, :, 0] - rgb[:, :, 2]) / 35))
        shape = np.clip((luma - soft_luma) * .41, -11, 11) + 23 * bright_steel
    grain *= unit((luma - 12) / 35)
    change += (grain + shape) * (coverage == 1) * np.minimum(1, 1.8 * interior)
    # Equal channel deltas keep the partial-hue test and the source dye
    # categories intact. Avoid independent channel clipping.
    change = np.clip(change, -rgb.min(axis=2), 255 - rgb.max(axis=2))
    rgb += change[..., None]
    result = np.empty((size[1], size[0], 4), np.uint8)
    result[:, :, :3] = np.rint(rgb).astype(np.uint8)
    result[:, :, 3] = np.rint(coverage * 255).astype(np.uint8)
    result[result[:, :, 3] == 0, :3] = 0
    return Image.fromarray(result)


def bake_group(source_dir, output_dir, frames, label, cyclic, masters):
    # Original draw position is (-centerX, -height-centerY).
    left = min(-f["centerX"] for f in frames) - 10
    top = min(-f["height"] - f["centerY"] for f in frames) - 10
    right = max(f["width"] - f["centerX"] for f in frames) + 10
    bottom = max(-f["centerY"] for f in frames) + 10
    canvas, rects = [], []
    yy, xx = np.indices((bottom-top, right-left), dtype=np.float32)
    canvas_grid = np.stack((xx, yy), axis=-1)
    origin = np.array((left, top), np.float32)
    for frame in frames:
        w, h = frame["width"], frame["height"]
        x, y = -frame["centerX"] - left, -h - frame["centerY"] - top
        rgba = np.zeros((bottom-top, right-left, 4), np.uint8)
        with Image.open(source_dir / frame["file"]) as image:
            rgba[y:y+h, x:x+w] = np.asarray(image.convert("RGBA"))
        canvas.append(rgba)
        rects.append((x, y, w, h))
    # Track in canvas coordinates, then express the sampled material in
    # logical coordinates shared by all groups and directions.
    tracks, reverse = sequence_uv(canvas, canvas_grid, cyclic)

    def logical(track):
        if track is None:
            return None
        uv, weight = track
        return uv + origin, weight

    rows = []
    for i, frame in enumerate(frames):
        hd = enhance(canvas[i], rects[i], logical(tracks[i]), logical(reverse.get(i)),
                     i / len(frames), MATERIALS[label], masters)
        relative = Path(label, *Path(frame["file"]).parts[1:])
        destination = output_dir / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        hd.save(destination, compress_level=3)
        rows.append({"file": str(relative), "group": frame["group"],
                     "direction": frame["direction"], "frame": frame["frame"],
                     "centerX": frame["centerX"] * DENSITY, "centerY": frame["centerY"] * DENSITY,
                     "width": hd.width, "height": hd.height})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--materials", type=Path, required=True)
    parser.add_argument("--group", type=int, help="Render only one action group per asset for review")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    source = json.loads((args.source_dir / "source-manifest.json").read_text())
    donor = next(x for x in source["targets"] if x["label"] == "gorget-pose-donor")
    masters = prepare_swatches(args.materials)
    output = {"density": DENSITY, "revision": 3,
              "scope": "Source-registered material with tracked grain and directional surface relief",
              "targets": []}
    for target in source["targets"]:
        label = target["label"]
        if label == "gorget-pose-donor":
            continue
        reconstructed = label == "scaled-gorget"
        frames = donor["frames"] if reconstructed else target["frames"]
        groups = defaultdict(list)
        for frame in frames:
            if args.group is None or frame["group"] == args.group:
                groups[frame["group"], frame["direction"]].append(frame)
        rows = []
        for (group, _), group_frames in sorted(groups.items()):
            ordered = sorted(group_frames, key=lambda frame: frame["frame"])
            rows.extend(bake_group(args.source_dir, args.output_dir, ordered, label,
                                   group in CYCLES[target["layout"]], masters))
        output["targets"].append({"label": label, "graphic": target["graphic"],
                                  "animationId": target["animationId"],
                                  "source": donor["label"] if reconstructed else label,
                                  "reconstructed": reconstructed,
                                  "frameCount": len(rows), "frames": rows})
        print(label, len(rows), flush=True)
    (args.output_dir / "manifest.json").write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    main()
