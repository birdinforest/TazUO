"""Split one illustrated ten-pose sheet and test source-anchored playback."""

import argparse
from importlib import import_module
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


detail = import_module("bake-dragon-walk-detail-review")
full, walk, audit = detail.full, detail.walk, detail.audit


def cut_sheet(board, output):
    pixels = full.read_rgba(board)
    height, width = pixels.shape[:2]
    for index in range(10):
        row, col = divmod(index, 5)
        tile = pixels[row*height//2:(row+1)*height//2, col*width//5:(col+1)*width//5].copy()
        mask = (tile[..., 3] >= 192).astype(np.uint8)
        count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
        if count < 2:
            raise ValueError(f"Cell {index:02d} contains no painted pose")
        component = 1 + stats[1:, cv2.CC_STAT_AREA].argmax()
        x, y, w, h, area = stats[component]
        if min(w, h) < 40 or area < .07*mask.size or x == 0 or y == 0 or x+w == tile.shape[1] or y+h == tile.shape[0]:
            raise ValueError(f"Cell {index:02d} contains an incomplete or clipped pose: {stats[component].tolist()}")
        tile[labels != component] = 0
        filename = output / f"frame-{index:02d}.png"
        Image.fromarray(tile[y:y+h, x:x+w]).save(filename)
        yield filename, (int(w), int(h))


def overlap(left, right):
    return float(np.count_nonzero(left & right) / max(np.count_nonzero(left | right), 1))


def register(source, baseline, filename, source_file, solver):
    h, w = source.shape[:2]
    coords = walk.grids(w, h, 4)
    source_rgb, _ = walk.rgba_sample(source, coords)
    anchor = full.fit_anchor("ten-grid", source_file, filename, solver)
    lookup = walk.remap(anchor.lookup, coords, border=cv2.BORDER_REPLICATE)
    painting = walk.remap(anchor.pixels, lookup, border=cv2.BORDER_REPLICATE)
    support = walk.remap(anchor.support, lookup)
    trustworthy = (support > .99) & (baseline[..., 3] == 255)
    near_wing = (source_rgb[..., 1]-.33*source_rgb[..., 0]-3)/30
    painted_wing = (painting[..., 1]-.33*painting[..., 0]-3)/30
    trustworthy &= abs(np.clip(near_wing, 0, 1)-np.clip(painted_wing, 0, 1)) < .34
    trustworthy &= (painting[..., 2] < .53*painting[..., 0]) | (source_rgb[..., 2] > .48*source_rgb[..., 0])
    mask = cv2.GaussianBlur(cv2.erode(trustworthy.astype(np.float32), np.ones((7, 7), np.uint8)), (0, 0), 1.1)
    confidence = cv2.resize(anchor.confidence, (w*4, h*4))
    weight = mask*np.clip((confidence-.36)/.64, 0, 1)*.88
    rgb = baseline[..., :3]*(1-weight[..., None]) + painting*weight[..., None]
    rgba = np.dstack((np.rint(np.clip(rgb, 0, 255)).astype(np.uint8), baseline[..., 3]))
    return repaint_spots(rgba, baseline, source), float(weight[baseline[..., 3] >= 128].mean())


def repaint_spots(pixels, baseline, source):
    repair = import_module("bake-dragon-walk-masters")
    pixels = repair.guard_new_spots(pixels, baseline, source, audit.spot_mask(baseline, source))
    return detail.repaint.finish_scale_pixels(pixels, source)


def run(root, output, hues):
    original = root/"source"
    baseline_dir = root/"dragon-walk-masters-review"
    old_masters = baseline_dir/"masters"
    manifest = json.loads((original/"source-manifest.json").read_text())
    frames = [f for t in manifest["targets"] if t["graphic"] == "0x003D"
              for f in t["frames"] if (f["group"], f["direction"]) == (0, 2)]
    assert [f["frame"] for f in frames] == list(range(10))
    cv2.setNumThreads(1)
    sources, signals, rects = full.place(frames, original)
    board = output/"ten-grid-painted.png"
    with Image.open(board) as image:
        board_size = image.size
    cuts = output/"frames-cut"
    cuts.mkdir(exist_ok=True)
    pieces = list(cut_sheet(board, cuts))
    solver = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    review_rows, results = [], []
    bands = {"prior": [], "cut": [], "registered": []}
    for i, (frame, source, (filename, painted_size)) in enumerate(zip(frames, sources, pieces, strict=True)):
        h, w = source.shape[:2]
        previous = audit.read(baseline_dir/"frames-4x"/f"frame-{i:02d}.png")
        with Image.open(filename) as cut:
            raw = np.asarray(cut.resize((w*4, h*4), Image.Resampling.BICUBIC))
        registered, coverage = register(source, previous, filename, original/frame["file"], solver)
        src_mask = source[..., 3] >= 128
        cut_mask = (cv2.resize(raw[..., 3], (w, h), interpolation=cv2.INTER_AREA) >= 128)
        leg_zone = np.s_[int(h*.69):, :int(w*.66)]
        historic = old_masters / ("archive" if i in (2, 7) else "") / f"pose-{i:02d}.png"
        old = full.read_rgba(historic)
        _, _, historic_w, historic_h = cv2.boundingRect((old[..., 3] >= 192).astype(np.uint8))
        record = {key: frame[key] for key in ("group", "direction", "frame")}
        record.update({
            "raw_painted_subject_size": painted_size,
            "previous_painted_subject_size": [historic_w, historic_h],
            "raw_source_silhouette_IoU": round(overlap(src_mask, cut_mask), 5),
            "raw_source_legs_IoU": round(overlap(src_mask[leg_zone], cut_mask[leg_zone]), 5),
            "registered_paint_mean_weight": round(coverage, 5),
            "whole_red_skin_spot_hits_before_after": [
                audit.count_spots(im, source, whole=True) for im in (previous, registered)],
        })
        for key, im in zip(bands, (previous, raw, registered), strict=True):
            bands[key].append(detail.measure(im, whole_only=key == "cut"))
        master = Image.fromarray(registered)
        for density, sprite in ((4, master), (2, master.resize((w*2, h*2), Image.Resampling.BOX))):
            path = Path(f"frames-{density}x", f"frame-{i:02d}.png")
            (output/path).parent.mkdir(exist_ok=True)
            pixels = np.asarray(sprite)
            assert np.array_equal(pixels[..., 3], audit.read(baseline_dir/path)[..., 3])
            entry = full.save_frame(frame, path, density, pixels, source, coverage)
            record[f"{density}x"] = entry
            sprite.save(output/path)
        review_rows.append((previous, raw, registered))
        results.append(record)
    detail.write_data(output/"manifest.json", {"graphic": "0x003D", "assetVersion": "5.0.0-walk-ten-grid-test.1",
                      "runtimeImported": False, "painted_board_size": board_size, "frames": results,
                      "mean_4x_detail": {name: detail.aggregate(rows) for name, rows in bands.items()}})
    detail.previews(output, sources, rects, review_rows, signals[0].shape, hues.read_bytes(),
                    ("Source MUL", "Multiple masters .5", "Ten cells cut / sized", "Ten cells registered"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("hues", type=Path)
    args = parser.parse_args()
    run(args.workspace, args.output, args.hues)
