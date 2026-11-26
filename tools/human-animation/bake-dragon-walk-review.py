"""Register one painted dragon master to the source side-walk cycle for review."""

import argparse
import json
from pathlib import Path
import struct

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# In frame-00 pixels. Master coordinates refer to its alpha >= 128 bounds
# after scaling to 191 x 142. Each pair is (source, master, landmark).
LANDMARKS = [
    ((1, 48), (1, 48), "snout tip"),
    ((13, 44), (13, 44), "eye"),
    ((29, 38), (30, 35), "upper horn"),
    ((31, 52), (34, 51), "rear horn"),
    ((19, 54), (21, 51), "jaw"),
    ((19, 68), (23, 67), "throat"),
    ((43, 74), (45, 73), "back of neck"),
    ((29, 89), (31, 87), "chest"),
    ((51, 92), (49, 94), "shoulder"),
    ((20, 106), (17, 107), "raised foreclaw"),
    ((54, 110), (55, 111), "front shin"),
    ((49, 136), (49, 137), "front foot tip"),
    ((67, 137), (68, 137), "front heel"),
    ((76, 132), (73, 130), "hind claws"),
    ((79, 118), (80, 118), "hind ankle"),
    ((78, 103), (79, 100), "hind knee"),
    ((91, 93), (87, 93), "hip"),
    ((103, 116), (101, 120), "far hind claw"),
    ((110, 92), (115, 92), "tail root"),
    ((127, 116), (128, 119), "tail bend"),
    ((151, 127), (152, 129), "tail center"),
    ((171, 126), (171, 128), "tail outer bend"),
    ((190, 109), (190, 111), "tail tip"),
    ((51, 2), (55, 2), "high wing joint"),
    ((49, 36), (50, 37), "high wing leading edge"),
    ((50, 68), (49, 68), "inner leading edge"),
    ((61, 41), (62, 41), "low wing joint"),
    ((66, 81), (65, 86), "wing root"),
    ((77, 61), (79, 61), "short wing rib"),
    ((88, 79), (88, 76), "membrane scallop"),
    ((83, 23), (83, 22), "upper wing contour"),
    ((115, 44), (116, 43), "upper wing contour"),
    ((134, 67), (136, 67), "outer membrane"),
    ((152, 90), (153, 92), "membrane tip"),
    ((164, 108), (163, 109), "long wing tip"),
]


def grids(width, height, density=1):
    yy, xx = np.indices((height * density, width * density), np.float32)
    return (np.stack((xx, yy), axis=-1) + .5) / density - .5


def remap(image, uv, interpolation=cv2.INTER_LINEAR, border=cv2.BORDER_CONSTANT):
    return cv2.remap(image, uv.astype(np.float32), None, interpolation, borderMode=border)


def thin_plate_map(points, values, grid):
    # Thin-plate interpolation registers the painted joints to the sprite
    # without breaking the transitions between nearby landmarks.
    def kernel(a, b):
        radius2 = ((a[:, None] - b[None, :]) ** 2).sum(axis=2)
        return radius2 * np.log(np.maximum(radius2, 1e-9))

    points = np.array(points, np.float64) / 100
    affine = np.column_stack((np.ones(len(points)), points))
    system = np.block([[kernel(points, points) + np.eye(len(points)) * .00015, affine],
                       [affine.T, np.zeros((3, 3))]])
    weights = np.linalg.solve(system, np.vstack((values, np.zeros((3, 2)))))
    flat = grid.reshape(-1, 2) / 100
    return (kernel(flat, points) @ weights[:-3] +
            np.column_stack((np.ones(len(flat)), flat)) @ weights[-3:]).reshape(grid.shape).astype(np.float32)


def motion_signal(image):
    # Give matching weight to the body outline and the original painted ribs.
    pixels = image.astype(np.float32)
    return np.rint((.51 * pixels[:, :, 0] + .26 * pixels[:, :, 1] + 61) *
                   (pixels[:, :, 3] / 255)).astype(np.uint8)


def traced_maps(images, grid):
    signals = [motion_signal(im) for im in images]
    maps = []
    for step in (1, -1):
        flow_solver = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        chain = {0: (grid, np.ones(grid.shape[:2], np.float32))}
        for n in range(1, len(images)):
            current, previous = (n * step) % len(images), ((n - 1) * step) % len(images)
            backward = flow_solver.calc(signals[current], signals[previous], None)
            forward = flow_solver.calc(signals[previous], signals[current], None)
            uv = grid + backward
            error = np.linalg.norm(backward + remap(forward, uv), axis=2)
            pigment_error = abs(signals[current].astype(np.float32) - remap(signals[previous], uv))
            prev_map, prev_confidence = chain[previous]
            trust = np.exp(-.13 * error**2 - .00014 * pigment_error**2)
            trust *= .30 + .70 * remap(prev_confidence, uv)
            chain[current] = (remap(prev_map, uv, border=cv2.BORDER_REPLICATE), trust)
        maps.append(chain)
    return maps


def prepare_master(path):
    with Image.open(path) as image:
        rgba = np.array(image.convert("RGBA"))
    visible = (rgba[:, :, 3] >= 128).astype(np.uint8)
    x, y, width, height = cv2.boundingRect(visible)
    # Extend real edge colors behind the source cutout; dark transparent pixels
    # in the supplied art cannot contaminate the material samples.
    _, nearest = cv2.distanceTransformWithLabels(1-visible, cv2.DIST_L2, 5,
                                                  labelType=cv2.DIST_LABEL_PIXEL)
    extended = np.vstack(([[0, 0, 0]], rgba[visible != 0, :3]))[nearest].astype(np.float32)
    return extended, visible.astype(np.float32), (x, y, width, height)


def rgba_sample(source, coords):
    rgba = source.astype(np.float32)
    alpha = rgba[:, :, 3] / 255
    coverage = remap(alpha, coords, border=cv2.BORDER_REPLICATE)
    rgb = remap(rgba[:, :, :3] * alpha[:, :, None], coords, border=cv2.BORDER_REPLICATE)
    return rgb / np.maximum(coverage[:, :, None], .001), coverage


def paint(master, lookup, chain, sprite, backup, rect, frame, density, count):
    master_rgb, valid, bounds = master
    x, y, w, h = rect
    zone = np.s_[y:y+h, x:x+w]
    size = (w*density, h*density)
    crop_grid = grids(w, h, density)
    source_rgb, alpha = rgba_sample(sprite, crop_grid)
    backup_rgb = cv2.resize(backup[:, :, :3], size, interpolation=cv2.INTER_CUBIC).astype(np.float32)
    bx, by, bw, bh = bounds
    scale = np.array((bw / 191, bh / 142), np.float32)
    samples, weights = [], []
    for track in chain:
        uv, trust = track[frame]
        map_xy = remap(lookup, uv, border=cv2.BORDER_REPLICATE)[zone]
        local = remap(map_xy, crop_grid, border=cv2.BORDER_REPLICATE)
        # Convert coordinates on a logical pixel grid into real master pixels.
        sample_xy = (local + .5) * scale + (bx - .5, by - .5)
        weight = cv2.resize(trust[zone], size, interpolation=cv2.INTER_LINEAR)
        support = remap(valid, sample_xy)
        samples.append(remap(master_rgb, sample_xy, border=cv2.BORDER_REPLICATE))
        weights.append(weight * (.15 + .85 * support))
    phase = frame/count
    mix = phase * phase * (3 - 2 * phase)
    # Blend the two optical-flow trajectories in color space. Both paths run
    # back to the same painted frame at the ends of the walk loop.
    weights[0] *= 1 - mix
    weights[1] *= mix
    support = weights[0] + weights[1]
    painted = (samples[0] * weights[0][...,None] + samples[1] * weights[1][...,None])
    painted /= np.maximum(support[...,None], .001)
    keep = np.clip((support - .065) / .56, 0, 1)
    # Fall back to the registered third edition only on parts where the
    # master does not track. Keep source-phase part shading for those areas.
    rgb = backup_rgb * (1 - keep[...,None]) + painted * keep[...,None]
    # At the transparent contour use the original associated-color sample
    # when the backup has too little coverage to recover a reliable color.
    alpha_v3 = cv2.resize(backup[:, :, 3], size, interpolation=cv2.INTER_LINEAR) / 255
    rim = np.clip((alpha-alpha_v3) * 2, 0, 1) * (1-keep)
    rgb = rgb * (1-rim[...,None]) + source_rgb * rim[...,None]
    alpha8 = np.rint(alpha*255).astype(np.uint8)
    output = np.dstack((np.rint(np.clip(rgb, 0, 255)).astype(np.uint8), alpha8))
    output[alpha8 == 0, :3] = 0
    return Image.fromarray(output), float(keep[alpha8 >= 128].mean())


def game_hue(image, hues):
    hue = 2944-1
    colors = struct.unpack_from("<32H", hues, (hue//8)*708+4+(hue%8)*88)
    lut = np.array([[(color>>shift & 31)*255//31 for shift in (10, 5, 0)] for color in colors], np.uint8)
    pixels = np.array(image)
    pixels[:, :, :3] = lut[pixels[:, :, 0]//8]
    return Image.fromarray(pixels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("hues", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    source = args.workspace/"source"
    backup = args.workspace/"versions/v3-material-detail/hd-2x"
    master = prepare_master(args.output/"reference-master.png")
    m = json.loads((source/"source-manifest.json").read_text())
    dragon = next(t for t in m["targets"] if t["label"] == "dragon-unmounted")
    frames = [f for f in dragon["frames"] if (f["group"], f["direction"]) == (0, 2)]
    assert [f["frame"] for f in frames] == list(range(10))
    left = min(-f["centerX"] for f in frames)-14
    top = min(-f["height"] - f["centerY"] for f in frames)-14
    width = max(f["width"] - f["centerX"] for f in frames)-left+14
    height = max(-f["centerY"] for f in frames)-top+14
    registered, sprites, rects = [], [], []
    for frame in frames:
        w, h = frame["width"], frame["height"]
        x, y = -frame["centerX"]-left, -h-frame["centerY"]-top
        with Image.open(source/frame["file"]) as image:
            sprite = np.array(image.convert("RGBA"))
        rects.append((x, y, w, h))
        canvas = np.zeros((height, width, 4), np.uint8)
        canvas[y:y+h, x:x+w] = sprite
        registered.append(canvas)
        sprites.append(sprite)
    grid = grids(width, height)
    source_points, master_points, _ = zip(*LANDMARKS)
    lookup = thin_plate_map(source_points, master_points, grid - rects[0][:2])
    chain = traced_maps(registered, grid)
    audit, previews = [], []
    hues = args.hues.read_bytes()
    for frame, meta in enumerate(frames):
        with Image.open(backup/meta["file"]) as image:
            v3 = image.convert("RGBA")
        audit_row = {key: meta[key] for key in ("group","direction","frame")}
        for density in (4, 2):
            result, share = paint(master, lookup, chain, sprites[frame], np.array(v3),
                                  rects[frame], frame, density, len(frames))
            p = args.output/f"frames-{density}x"/f"frame-{frame:02}.png"
            p.parent.mkdir(exist_ok=True)
            result.save(p)
            # Alpha after filtering back to logic scale must retain each source pixel.
            down = np.array(result)[:,:,3].astype(float).reshape(meta["height"],density,meta["width"],density)
            assert np.array_equal(down.mean((1,3)) >= 128, sprites[frame][:,:,3] >= 128)
            audit_row[f"{density}x"] = {"file": str(p.relative_to(args.output)),
                                       "size": list(result.size),
                                       "center": [meta["centerX"]*density,meta["centerY"]*density],
                                       "meanMasterWeight": round(share, 4)}
            if density == 2:
                previews.append((Image.fromarray(sprites[frame]), v3, result))
        audit.append(audit_row)
    (args.output/"review-manifest.json").write_text(json.dumps({
        "scope": "Dragon 0x003D side walk only. Approval preview.",
        "graphic": "0x003D", "reference": "reference-master.png",
        "previewFrameMilliseconds": 100, "landmarks": LANDMARKS, "frames": audit}, indent=2)+"\n")
    make_previews(args.output, previews, rects, (width,height), hues)


def make_previews(output, previews, rects, size, hues):
    w, h = size
    cell = w*2+16
    font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 17)
    colors = []
    for dyed in (False, True):
        motion = []
        for number, (images, rect) in enumerate(zip(previews, rects)):
            canvas = Image.new("RGBA", (cell*3, h*2+51), "#242c34")
            draw = ImageDraw.Draw(canvas)
            for col, (image, title) in enumerate(zip(images, ("Original", "Revision 3", "Painted walk candidate"))):
                if col == 0:
                    image = image.resize((image.width*2, image.height*2), Image.Resampling.NEAREST)
                if dyed:
                    image = game_hue(image, hues)
                x, y = rect[:2]
                canvas.alpha_composite(image, (col*cell+8+x*2, 30+y*2))
                draw.text((col*cell+13, 8), title, font=font, fill="#e5e9ed")
            draw.text((13, h*2+32), f"Source frame {number+1:02}/10   ·   " +
                      ("Hue 2944 (offline palette)" if dyed else "Base color"), font=font, fill="#b6c5cf")
            motion.append(canvas.convert("RGB"))
        name = "walk-hue-2944" if dyed else "walk-base-color"
        motion[0].save(output/f"{name}.gif", save_all=True, append_images=motion[1:], duration=100, loop=0)
        colors.append(motion[0])
    comparison = Image.new("RGB", (colors[0].width, colors[0].height*2))
    for y, image in enumerate(colors):
        comparison.paste(image, (0, image.height*y))
    comparison.save(output/"comparison.png", optimize=True)


if __name__ == "__main__":
    main()
