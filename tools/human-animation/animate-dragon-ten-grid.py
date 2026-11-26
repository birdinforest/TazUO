"""Animate the ten painted poses at one scale, independently of the MUL poses."""

import argparse
from importlib import import_module
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


full = import_module("bake-dragon-full-review")
walk = full.review
STRENGTHS = (0.0, .45, .8)
WIDTH, HEIGHT = 380, 264
GROUND = 242
LOGICAL_WIDTH = 230
LOGICAL_HEIGHT = 160
ANCHOR = (80, 147)


def place(cut, x, y):
    canvas = np.zeros((HEIGHT, WIDTH, 4), np.uint8)
    h, w = cut.shape[:2]
    canvas[y:y+h, x:x+w] = cut
    return canvas


def tail_tip(frame):
    y, x = np.where(frame[..., 3] >= 192)
    newest = x >= x.max()-3
    return np.array([np.median(x[newest]), np.median(y[newest])])


def floor(frame):
    return int(np.where(frame[..., 3] >= 192)[0].max())


def body_offsets(centered, solver):
    reference = walk.motion_signal(centered[0])
    offsets = []
    y, x = np.indices(reference.shape)
    # Shoulder and the lower neck can locate the body without pinning
    # either wing tips or the foot that is in swing phase.
    torso = (x >= 77) & (x <= 162) & (y >= 91) & (y <= 164) & (reference > 85)
    for frame in centered:
        signal = walk.motion_signal(frame)
        movement = solver.calc(reference, signal, None)
        offset = np.median(movement[torso], axis=0)
        offsets.append(np.rint(np.clip(offset, -10, 10)).astype(int))
    return np.array(offsets)


def curve(values):
    return (np.roll(values, 1, axis=0) + 2*values + np.roll(values, -1, axis=0)) / 4


def warp_rgba(frame, uv):
    rgba = frame.astype(np.float32)
    rgba[..., :3] *= rgba[..., 3:4]/255
    rgba = walk.remap(rgba, uv)
    rgba[..., :3] *= 255 / np.maximum(rgba[..., 3:4], 1)
    pixels = np.rint(np.clip(rgba, 0, 255)).astype(np.uint8)
    pixels[pixels[..., 3] == 0, :3] = 0
    return pixels


def settle_feet(frame):
    shift = GROUND-floor(frame)
    if shift == 0:
        return frame
    grid = walk.grids(WIDTH, HEIGHT)
    xx, yy = np.moveaxis(grid, 2, 0)
    foot = np.clip((243-xx)/26, 0, 1)*np.clip((yy-(GROUND-37))/27, 0, 1)
    grid[..., 1] -= shift*foot*foot*(3-2*foot)
    return warp_rgba(frame, grid)


def warp_tail(frame, target, strength):
    point = tail_tip(frame)
    delta = np.clip((target-point)*strength, -6, 6)
    if np.max(abs(delta)) < .05:
        return frame.copy(), delta
    grid = walk.grids(WIDTH, HEIGHT)
    xx, yy = np.moveaxis(grid, 2, 0)
    x_blend = np.clip((xx-(point[0]-60))/54, 0, 1)
    y_blend = np.clip((yy-(point[1]-33))/22, 0, 1)
    influence = x_blend*x_blend*(3-2*x_blend)*y_blend
    # Interpolate premultiplied color so the transparent rim stays clean.
    return warp_rgba(frame, grid - influence[..., None]*delta), delta


def motion_summary(frames):
    points = np.array([tail_tip(im) for im in frames])
    transitions = np.roll(points, -1, axis=0)-points
    acceleration = np.roll(transitions, -1, axis=0)-transitions
    return {
        "tail_tip_positions": points.tolist(),
        "tail_cyclic_acceleration_rms": float(np.sqrt((acceleration**2).sum(axis=1).mean())),
        "tail_seam_step": float(np.linalg.norm(transitions[-1])),
        "planted_floor_y": [floor(im) for im in frames],
    }


def previews(output, original, aligned, result):
    labels = ("Cut only / same scale", "Ground aligned", "Body, ground and tail refined")
    for scale in (1, 2):
        w, h = LOGICAL_WIDTH*scale, LOGICAL_HEIGHT*scale
        rendered = []
        for index, variants in enumerate(zip(original, aligned, result, strict=True)):
            canvas = Image.new("RGBA", (3*w, h+34), "#27313a")
            draw = ImageDraw.Draw(canvas)
            for col, (label, sprite) in enumerate(zip(labels, variants, strict=True)):
                draw.line((col*w, 18+ANCHOR[1]*scale, (col+1)*w-1, 18+ANCHOR[1]*scale), fill="#536471")
                draw.text((col*w+7, 4), label, fill="white")
                canvas.alpha_composite(Image.fromarray(sprite).resize((w, h), Image.Resampling.LANCZOS), (col*w, 18))
            draw.text((7, h+19), f"Pose {index:02d}  |  100 ms  |  {scale}x viewing scale", fill="white")
            rendered.append(canvas.convert("RGB"))
        name = "walk-comparison" if scale == 1 else "walk-comparison-enlarged"
        rendered[0].save(output/f"{name}.gif", save_all=True, append_images=rendered[1:],
                         duration=100, loop=0, optimize=False)


def run(cut_dir, output):
    cv2.setNumThreads(1)
    cuts = [full.read_rgba(cut_dir/f"frame-{i:02d}.png") for i in range(10)]
    centered = [place(cut, 21, 12) for cut in cuts]
    solver = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    measured = body_offsets(centered, solver)
    smooth = curve(measured)
    anchors = []
    aligned = []
    settled = []
    root_y = GROUND-floor(cuts[0])
    for i, cut in enumerate(cuts):
        # Preserve some slow body motion. Compare the floor-only version
        # with one that shares the correction between body and toes.
        x = int(np.rint(21-measured[i, 0]+smooth[i, 0]*.35))
        contact_y = GROUND-floor(cut)
        body_y = root_y-measured[i, 1]+smooth[i, 1]*.35
        shift = int(np.rint(np.clip((body_y-contact_y)*.65, -5, 5)))
        anchors.append([x, contact_y+shift])
        aligned.append(place(cut, x, contact_y))
        settled.append(settle_feet(place(cut, x, contact_y+shift)))
    goal = curve(np.array([tail_tip(im) for im in settled]))
    variants = {}
    metrics = {"cut": motion_summary(centered), "aligned": motion_summary(aligned),
               "feet_adjusted": motion_summary(settled)}
    for strength in STRENGTHS:
        images, shifts = zip(*(warp_tail(im, target, strength)
                               for im, target in zip(settled, goal, strict=True)), strict=True)
        variants[strength] = images
        scores = motion_summary(images)
        scores["tail_local_shifts"] = np.array(shifts).round(4).tolist()
        assert scores["planted_floor_y"] == [GROUND]*10
        # The deformed area is solely the distal tail, outside the feet.
        assert all(np.array_equal(a[:, :230], b[:, :230]) for a, b in zip(settled, images, strict=True))
        metrics[str(strength)] = scores
    selected = min(STRENGTHS, key=lambda value: metrics[str(value)]["tail_cyclic_acceleration_rms"])
    final = variants[selected]
    records = []
    for i, frame in enumerate(final):
        record = {"frame": i, "source_cut": f"frame-{i:02d}.png", "painted_origin": anchors[i]}
        master = Image.fromarray(frame)
        for density in (2, 4):
            size = (LOGICAL_WIDTH*density, LOGICAL_HEIGHT*density)
            filename = Path(f"frames-{density}x", f"frame-{i:02d}.png")
            (output/filename).parent.mkdir(parents=True, exist_ok=True)
            sprite = master.resize(size, Image.Resampling.LANCZOS)
            sprite.save(output/filename)
            record[f"{density}x"] = {
                "file": filename.as_posix(), "size": size,
                "center": [ANCHOR[0]*density, (ANCHOR[1]-LOGICAL_HEIGHT)*density],
            }
        records.append(record)
    (output/"manifest.json").write_text(json.dumps({
        "graphic": "0x003D", "assetVersion": "5.0.0-walk-ten-grid-motion.1", "runtimeImported": False,
        "loop": True, "frame_ms": 100, "logical_size": [LOGICAL_WIDTH, LOGICAL_HEIGHT],
        "anchor_from_top_left": ANCHOR, "selected_tail_strength": selected,
        "body_offsets": measured.tolist(), "motion": metrics, "frames": records,
        "body_vertical_positions_before_after": [
            [int(GROUND-floor(cut)+offset[1]), int(origin[1]+offset[1])]
            for cut, offset, origin in zip(cuts, measured, anchors, strict=True)],
    }, indent=2)+"\n")
    previews(output, centered, aligned, final)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cuts", type=Path)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    run(options.cuts, options.output)
