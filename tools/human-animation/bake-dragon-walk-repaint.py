"""Register independently painted walk poses and render a source-size review."""

import argparse
from importlib import import_module
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


full = import_module("bake-dragon-full-review")
walk = full.review
BOARDS = {"key-poses": (0, 2, 5, 7), "other-poses": (1, 3, 6, 8)}


def cut_board(path, frames, masters):
    rgba = full.read_rgba(path)
    for index, frame in enumerate(frames):
        row, col = divmod(index, 2)
        h, w = rgba.shape[:2]
        cell = rgba[row*h//2:(row+1)*h//2, col*w//2:(col+1)*w//2].copy()
        mask = (cell[..., 3] >= 192).astype(np.uint8)
        count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
        if count < 2:
            raise ValueError(f"Missing painted pose {frame} in {path}")
        _, _, width, height, _ = stats[1 + stats[1:, cv2.CC_STAT_AREA].argmax()]
        if width >= cell.shape[1] or height >= cell.shape[0]:
            raise ValueError(f"Painted pose {frame} touches both cell edges")
        component = 1 + stats[1:, cv2.CC_STAT_AREA].argmax()
        cell[labels != component] = 0
        destination = masters / f"pose-{frame:02d}.png"
        Image.fromarray(cell).save(destination)
        yield frame, destination


def make_seeds(masters, frames, source_dir, signals, rects, solver, boards=BOARDS):
    seeds = []
    for board, indexes in boards.items():
        for index, painting in cut_board(masters / f"{board}-painted.png", indexes, masters):
            anchor = full.fit_anchor(str(index), source_dir / frames[index]["file"], painting, solver)
            x, y, w, h = rects[index]
            lookup = np.zeros((*signals[index].shape, 2), np.float32)
            trust = np.zeros(signals[index].shape, np.float32)
            lookup[y:y+h, x:x+w] = anchor.lookup
            trust[y:y+h, x:x+w] = anchor.confidence
            seeds.append((index, anchor, lookup, trust))
    return sorted(seeds)


def repair_skin_samples(art, source_rgb, alpha, support):
    red, green, blue = np.moveaxis(art, 2, 0)
    sr, sg, sb = np.moveaxis(source_rgb, 2, 0)
    # Pale paint sampled onto opaque red scales is a correspondence error.
    # Leave the original cream horns/claws, wing membranes and rim alone.
    source_skin = (sr > 65) & (sg < .48*sr) & (sb < .34*sr)
    interior = cv2.erode(alpha, np.ones((9, 9), np.uint8)) > .95
    mismatch = np.clip((blue - .54*red) / 36, 0, 1)
    mismatch *= source_skin & interior & (green > .59*red) & (support > .1)
    trusted = ((blue < .48*red) & source_skin & (support > .6)).astype(np.float32)
    local_coverage = cv2.GaussianBlur(trusted, (0, 0), 8)
    local_color = cv2.GaussianBlur(art * trusted[..., None], (0, 0), 8)
    local_color /= np.maximum(local_coverage[..., None], .001)
    weight = mismatch * np.clip(local_coverage / .22, 0, 1)
    return art*(1-weight[..., None]) + local_color*weight[..., None]


def restore_scale_color(rgb, source_rgb, alpha, texture):
    red, green, blue = np.moveaxis(rgb, 2, 0)
    sr, sg, sb = np.moveaxis(source_rgb, 2, 0)
    skin = (sr > 72) & (sg < .53*sr) & (sb < .41*sr)
    interior = cv2.erode(alpha, np.ones((7, 7), np.uint8)) > .98
    skin = skin & interior

    # Estimate the paint-to-source color offset over neighboring scales.
    # A traced shadow on the wrong scale can then be detected even when
    # the blended pixel is still reddish or brighter than the source.
    delta = rgb - source_rgb
    quantized = np.clip(np.rint(delta)+128, 0, 255).astype(np.uint8)
    local_offset = np.stack(
        [cv2.medianBlur(channel.copy(), 41) for channel in np.moveaxis(quantized, 2, 0)],
        axis=-1,
    ).astype(np.float32) - 128
    expected = np.clip(source_rgb + local_offset, 0, 255)
    er, eg, eb = np.moveaxis(expected, 2, 0)
    color_shift = ((.5*green + .5*blue)/np.maximum(red, 1)
                   - (.5*eg + .5*eb)/np.maximum(er, 1))
    deficit = er - red
    chromatic = np.clip((color_shift - .008) / .034, 0, 1)
    isolated = np.clip((deficit - 6) / 15, 0, 1)
    # Keep some variation at the scale seams rather than flattening them.
    correction = np.maximum(chromatic * isolated, np.clip((deficit - 17)/21, 0, 1))
    correction *= skin
    marked = (correction > .28).astype(np.uint8)
    heal = cv2.dilate(marked, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    heal *= skin.astype(np.uint8)
    feather = cv2.GaussianBlur(heal.astype(np.float32), (0, 0), 1.8) * skin
    # Work on the registered high-frequency detail independently from the
    # source shading, so a healed patch still carries the nearby scales.
    detail = rgb - cv2.GaussianBlur(rgb, (0, 0), 2.3)
    clean = cv2.inpaint(np.clip(np.rint(detail)+128, 0, 255).astype(np.uint8), heal, 4, cv2.INPAINT_TELEA)
    rebuilt = expected + (clean.astype(np.float32) - 128)*.65 + texture[..., None]
    rgb = rgb + (rebuilt - rgb) * np.maximum(correction, feather)[..., None]

    return rgb


def finish_scale_pixels(pixels, original):
    # Check the quantized export because the visible color is 8-bit.
    h, w = pixels.shape[:2]
    torso = np.zeros((h, w), dtype=bool)
    torso[int(.55*h):int(.96*h), int(.29*w):int(.67*w)] = True
    guide = cv2.resize(original, (w, h), interpolation=cv2.INTER_LINEAR)
    gr, gg, gb, ga = np.moveaxis(guide.astype(np.float32), 2, 0)
    visible_scales = torso & (pixels[..., 3] == 255) & (ga >= 253)
    visible_scales &= (gr > 100) & (gg < .52*gr) & (gb < .40*gr)
    for _ in range(16):
        red, green, blue = np.moveaxis(pixels[..., :3].astype(np.float32), 2, 0)
        red_median = cv2.medianBlur(pixels[..., 0].copy(), 23).astype(np.float32)
        ratio = np.clip((green + blue)*127.5/np.maximum(red, 1), 0, 255).astype(np.uint8)
        ratio_median = cv2.medianBlur(ratio, 23).astype(np.float32)
        residual = visible_scales & (red_median - red >= 15) & (ratio - ratio_median >= 8)
        if not residual.any():
            break
        # The other channels retain neighboring color variation. Raising
        # the deficient red channel also restores the local red chroma.
        pixels[residual, 0] = red_median[residual] - 9
    return pixels


def paint(source, prior, rect, tracks, texture):
    x, y, w, h = rect
    density = 4
    coords = walk.grids(w, h, density)
    base, alpha = walk.rgba_sample(prior, (coords + .5)*density - .5)
    source_rgb, source_alpha = walk.rgba_sample(source, coords)
    assert np.max(abs(alpha - source_alpha)) <= .002
    zone = np.s_[y:y+h, x:x+w]
    red, green, _ = np.moveaxis(source_rgb, 2, 0)
    wing = np.clip((green - .33*red - 3) / 30, 0, 1)
    paint_sum = np.zeros_like(base)
    coverage = np.zeros_like(alpha)
    normalizer = 0
    for anchor, lookup, confidence, distance in tracks:
        uv = walk.remap(lookup[zone], coords, border=cv2.BORDER_REPLICATE)
        art = walk.remap(anchor.pixels, uv, border=cv2.BORDER_REPLICATE)
        support = walk.remap(anchor.support, uv)
        art = repair_skin_samples(art, source_rgb, source_alpha, support)
        trust = cv2.resize(confidence[zone], (w*density, h*density))
        art_wing = np.clip((art[..., 1] - .33*art[..., 0] - 3) / 30, 0, 1)
        # Prevent an amber membrane from painting over a leg or wing finger.
        agreement = 1 - .60*abs(wing - art_wing)
        weight = 1 / (1 + distance)**2
        support = support * trust * agreement * weight
        paint_sum += art * support[..., None]
        coverage += support
        normalizer += weight
    art = paint_sum / np.maximum(coverage[..., None], .001)
    # Head and feet receive the strongest update. Preserve the existing
    # wing body's shading continuity where the new correspondence is weak.
    xx, yy = np.moveaxis(coords, 2, 0)
    head = np.clip((.34*w - xx) / (.13*w), 0, 1) * np.clip((.68*h - yy) / (.14*h), 0, 1)
    feet = np.clip((yy - .64*h) / (.12*h), 0, 1) * np.clip((.66*w - xx) / (.16*w), 0, 1)
    blend = np.clip(coverage / normalizer * 1.25, 0, 1) * (.66 + .30*np.maximum(head, feet))
    rgb = base*(1-blend[..., None]) + art*blend[..., None]
    # A weak match can also expose a dark mark from the old paint where
    # the current source shows red scales. Correct only small, cool dips
    # inside those scales, with neighboring color as the reference.
    red, green, blue = np.moveaxis(rgb, 2, 0)
    sr, sg, sb = np.moveaxis(source_rgb, 2, 0)
    local_red = cv2.medianBlur(np.rint(red).astype(np.uint8), 15).astype(np.float32)
    local_blue = cv2.medianBlur(np.rint(blue).astype(np.uint8), 15).astype(np.float32)
    is_skin = (sr > 90) & (sg < .47*sr) & (sb < .33*sr)
    interior = cv2.erode(source_alpha, np.ones((9, 9), np.uint8)) > .95
    cool = blue / np.maximum(red, 1) - local_blue / np.maximum(local_red, 1)
    dip = np.clip((local_red - red - 13) / 29, 0, 1) * np.clip((cool - .035) / .14, 0, 1)
    dip *= is_skin & interior & (sr > red + 9)
    local_rgb = np.stack([cv2.medianBlur(np.rint(c).astype(np.uint8), 15) for c in (red, green, blue)], axis=-1)
    rgb += (local_rgb - rgb) * dip[..., None]
    rgb = restore_scale_color(rgb, source_rgb, source_alpha, texture)
    opacity = np.rint(source_alpha*255).astype(np.uint8)
    pixels = np.dstack((np.rint(np.clip(rgb, 0, 255)).astype(np.uint8), opacity))
    pixels[opacity == 0, :3] = 0
    return Image.fromarray(pixels), float(blend[opacity >= 128].mean())


def write_preview(output, frames, rects, previews, width, height, hues):
    for dyed in (False, True):
        stills = []
        for frame, (x, y, w, h), variants in zip(frames, rects, previews, strict=True):
            sheet = Image.new("RGBA", (width*4, height+34), "#252f3a")
            draw = ImageDraw.Draw(sheet)
            labels = ("Source", "Previous HD", "Repaint 2x", "Repaint 4x")
            for i, (image, label) in enumerate(zip(variants, labels, strict=True)):
                if dyed:
                    image = walk.game_hue(image, hues)
                sprite = image.resize((w, h), Image.Resampling.BOX)
                sheet.alpha_composite(sprite, (i*width+x, 20+y))
                draw.text((i*width+10, 5), label, fill="white")
            draw.text((10, height+18), f"Frame {frame['frame']:02d}  |  1x game pixels  |  "
                      + ("Hue 2944" if dyed else "Base color"), fill="white")
            stills.append(sheet.convert("RGB"))
        name = "walk-game-size-hue-2944" if dyed else "walk-game-size"
        stills[0].save(output/f"{name}.gif", save_all=True, append_images=stills[1:],
                       duration=100, loop=0, optimize=False)
        if not dyed:
            stills[0].save(output/"comparison.png")


def bake(workspace, output, hues):
    source_dir = workspace / "source"
    manifest = json.loads((source_dir / "source-manifest.json").read_text())
    target = next(t for t in manifest["targets"] if t["graphic"] == "0x003D")
    frames = [f for f in target["frames"] if (f["group"], f["direction"]) == (0, 2)]
    assert [f["frame"] for f in frames] == list(range(10))
    cv2.setNumThreads(1)
    solver = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    images, signals, rects = full.place(frames, source_dir)
    seeds = make_seeds(output / "masters", frames, source_dir, signals, rects, solver)
    motion = full.motion_maps(signals, solver, cyclic=True)
    h, w = signals[0].shape
    grid = walk.grids(w, h)
    texture_seed = (0, None, grid, np.ones((h, w), np.float32))
    master = full.read_rgba(workspace / "dragon-walk-review/reference-master-square.png")
    scale_crop = master[665:740, 530:625, :3] @ np.array([.5, .35, .15], np.float32)
    scale_texture = np.clip(scale_crop - cv2.GaussianBlur(scale_crop, (0, 0), 5), -18, 18)
    records, previews = [], []
    for index, (frame, source, rect) in enumerate(zip(frames, images, rects, strict=True)):
        with Image.open(workspace / "dragon-walk-review/frames-4x" / f"frame-{index:02d}.png") as old:
            prior = old.convert("RGBA")
        tracks = full.selected_tracks(seeds, index, len(frames), motion, cyclic=True)
        x, y, crop_w, crop_h = rect
        coords = walk.grids(crop_w, crop_h, 4)
        phase = index / len(frames)
        texture = np.zeros(coords.shape[:2], np.float32)
        for direction, weight in ((1, 1-phase), (-1, phase)):
            _, uv, _, _ = full.track_to(texture_seed, index, direction, len(frames), motion, True)
            sample = walk.remap(uv[y:y+crop_h, x:x+crop_w], coords, border=cv2.BORDER_REPLICATE)
            texture += walk.remap(scale_texture, sample*6, border=cv2.BORDER_REFLECT_101)*weight
        result, weight = paint(source, np.asarray(prior), rect, tracks, texture)
        rgba = np.array(result)
        for _ in range(2):
            rgba = finish_scale_pixels(rgba, source)
        result = Image.fromarray(rgba)
        entry = {key: frame[key] for key in ("group", "direction", "frame")}
        entry["paintedPoses"] = [int(track[0].family) for track in tracks]
        entry["sourceFootContactMaskPreserved"] = True
        for density, sprite in ((4, result), (2, result.resize((result.width//2, result.height//2), Image.Resampling.BOX))):
            path = Path(f"frames-{density}x", f"frame-{index:02d}.png")
            (output/path).parent.mkdir(parents=True, exist_ok=True)
            sprite.save(output/path)
            entry[f"{density}x"] = full.save_frame(frame, path, density, np.asarray(sprite), source, weight)
        records.append(entry)
        previews.append((Image.fromarray(source), prior, sprite, result))
    h, w = signals[0].shape
    write_preview(output, frames, rects, previews, w, h, hues.read_bytes())
    (output/"manifest.json").write_text(json.dumps({
        "graphic": "0x003D", "assetVersion": "5.0.0-walk-review.3", "runtimeImported": False,
        "frameCount": len(records), "reviewFrameMilliseconds": 100, "frames": records,
    }, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("hues", type=Path)
    args = parser.parse_args()
    bake(args.workspace, args.output, args.hues)
