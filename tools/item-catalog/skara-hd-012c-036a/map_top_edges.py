"""Read, align, and remeasure straight outer edges from observed map pairs."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assemblies import LIMIT, SCENES, assess, picture, position
from batch_prepare import OUT, read, write
from render import check_maps


SCALE = 4
EXTERIOR = {"albedo": 0, "faces": 0, "normal": (128, 128, 255), "ao": 255, "roughness": 255}


def span(row, graphic, items):
    """Report the supported interior of each native straight segment."""
    lo, hi = row["continuousTopSourceColumns"][graphic]
    xs = np.arange((lo + 1) * SCALE, (hi - 1) * SCALE)
    a, b = row["graphics"]
    p = (graphic, 0, 0) if graphic == a else (graphic, *row["tileOffset"][:2])
    ox, oy = position(p, items)
    slope = row["slope"]
    desired = (row["worldPhase"] - oy + slope * ox) * SCALE + slope * xs
    return xs, desired


def load_maps(entry):
    return {
        name: np.array(Image.open(OUT / channel["file"]))
        for name, channel in entry["channels"].items()
    }


def measure(row, photos, items):
    results = {}
    for graphic in row["graphics"]:
        opacity = photos[graphic][..., 3] >= 128
        xs, desired = span(row, graphic, items)
        run = opacity[:, xs]
        if not run.any(axis=0).all():
            return {"status": "review", "reason": "Some columns have no visible edge."}
        residual = (run.argmax(axis=0) - desired) / SCALE
        results[graphic] = {
            "sampleColumns4x": [int(xs[0]), int(xs[-1]) + 1],
            "sampleCount": len(xs),
            "phaseErrorOriginalPx": [float(residual.min()), float(residual.max())],
        }
    extents = [v["phaseErrorOriginalPx"] for v in results.values()]
    difference = max(0, *(hi for _, hi in extents)) - min(0, *(lo for lo, _ in extents))
    return {
        "status": "top-edge-pass" if difference < LIMIT else "review",
        "maxDeviationOriginalPx": difference,
        "samples": results,
    }


def plan(pairs, photos, items):
    # Each column must have a single supported physical edge. Leave conflicting
    # columns intact and let the persisted measurements send them to review.
    targets = defaultdict(lambda: defaultdict(set))
    for row in pairs:
        for graphic in row["graphics"]:
            xs, desired = span(row, graphic, items)
            for col, y in zip(xs, desired):
                targets[graphic][int(col)].add(int(y))
    rows = {}
    for graphic, values in targets.items():
        a = photos[graphic][..., 3] >= 128
        top = a.argmax(axis=0)
        valid = a.any(axis=0)
        fixes = {}
        for x, ys in values.items():
            if len(ys) != 1 or not valid[x]:
                continue
            target = next(iter(ys))
            if 0 <= target < len(a) and abs(target - top[x]) <= 12:
                fixes[x] = target
        if not fixes:
            continue
        shift = np.zeros(a.shape[1], dtype=np.int16)
        for x, target in fixes.items():
            shift[x] = target - top[x]
        for x, target in fixes.items():
            # Ease out where the analytic edge meets the unconstrained finish.
            for offset in (-2, -1, 1, 2):
                neighbor = x + offset
                if 0 <= neighbor < len(shift) and neighbor not in values and valid[neighbor]:
                    shift[neighbor] = np.rint((target - top[x]) * (3 - abs(offset)) / 3)
        if not shift.any():
            continue
        y = np.arange(a.shape[0])[:, None]
        edge = top + shift
        falloff = np.clip(1 - np.maximum(y - edge - 7, 0) / 21, 0, 1)
        sample = y - np.rint(falloff * shift).astype(np.int16)
        rows[graphic] = sample
    return rows


def resample(name, pixels, sample):
    cols = np.arange(sample.shape[1])
    remapped = pixels[np.clip(sample, 0, len(pixels) - 1), cols]
    remapped[(sample < 0) | (sample >= len(pixels))] = EXTERIOR[name]
    return remapped


def interior_openings(albedo):
    clear = np.uint8(albedo[..., 3] < 128)
    _, _, components, _ = cv2.connectedComponentsWithStats(clear, connectivity=4)
    height, width = clear.shape
    return sum(
        area >= 3 * SCALE**2 and x > 0 and y > 0 and x + w < width and y + h < height
        for x, y, w, h, area in components[1:]
    )


def update(graphic, entry, sample, items):
    maps = load_maps(entry)
    new = {name: resample(name, pixels, sample) for name, pixels in maps.items()}
    check_maps(new, items[graphic]["size"])
    for name, pixels in new.items():
        record = entry["channels"][name]
        path = OUT / record["file"]
        temporary = path.with_suffix(".png.tmp")
        Image.fromarray(pixels).save(temporary, format="PNG")
        temporary.replace(path)
        record["sha256"] = sha256(path.read_bytes()).hexdigest()
    y, x = np.nonzero(new["albedo"][..., 3])
    bbox = [int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1]
    reference = items[graphic]["bbox"]
    entry["design"]["bbox4x"] = bbox
    entry["design"]["visibleHeightDeviationOriginalPx"] = abs(
        (bbox[3] - bbox[1]) / SCALE - (reference[3] - reference[1])
    )
    write(OUT / f"sprites/{graphic}/meta.json", entry)


def example_board(groups, before, after, items):
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)
    classes = set()
    cards = []
    for row in groups:
        if row["after"]["status"] != "top-edge-pass" or row["before"]["status"] == "top-edge-pass":
            continue
        category = row["names"][0]
        if category in classes:
            continue
        classes.add(category)
        a, b = row["graphics"]
        placements = [(a, 0, 0), (b, *row["tileOffset"][:2])]
        anchors = [position(p, items) for p in placements]
        lo = np.min(anchors, axis=0)
        hi = np.max([np.asarray(point) + items[g]["size"]
                     for point, (g, *_) in zip(anchors, placements)], axis=0)
        width, height = ((hi - lo) * SCALE).tolist()
        board = Image.new("RGBA", (3 * (width + 28), height + 68), "#273139")
        draw = ImageDraw.Draw(board)
        deviation = row["after"]["maxDeviationOriginalPx"]
        title = f"{a} / {b}    {category}    shared outer edge {deviation:.3f} original px"
        draw.text((9, 7), title, font=font, fill="#fff2dc")
        original = {}
        for g in (a, b):
            with Image.open(OUT / items[g]["source"]) as src:
                original[g] = np.array(src.resize(tuple(v * SCALE for v in src.size), Image.Resampling.NEAREST))
        for panel, (caption, frames) in enumerate((("UO original", original), ("Initial HD", before), ("Aligned HD", after))):
            start = panel * (width + 28)
            draw.text((start + 9, 32), caption, font=font, fill="#fff2dc")
            for loc, (g, *_) in zip(anchors, placements):
                x, y = ((np.asarray(loc) - lo) * SCALE).tolist()
                board.alpha_composite(Image.fromarray(frames[g]), (start + 14 + x, 56 + y))
        cards.append(board)
        if len(cards) == 6:
            break
    if cards:
        combined = Image.new("RGBA", (max(x.width for x in cards), sum(x.height for x in cards)), "#273139")
        y = 0
        for card in cards:
            combined.alpha_composite(card, (0, y))
            y += card.height
        path = OUT / "review/map-top-edges.png"
        combined.save(path)
        return path.relative_to(OUT).as_posix()
    return None


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Update the offline candidates and write the report.")
    args = parser.parse_args()
    items = read(OUT / "items.json")
    pairs = read(OUT / "map-straight-top-pairs.json")
    manifest_path = OUT / "manifest.json"
    manifest = read(manifest_path)
    entries = manifest["items"]
    graphics = list(dict.fromkeys(g for row in pairs for g in row["graphics"]))
    before = {
        g: np.array(Image.open(OUT / entries[g]["channels"]["albedo"]["file"]))
        for g in graphics
    }
    remap = plan(pairs, before, items)
    after = dict(before)
    for g, locations in list(remap.items()):
        updated = resample("albedo", before[g], locations)
        if interior_openings(before[g]) != interior_openings(updated):
            del remap[g]
            continue
        after[g] = updated
    for scene_name, (scene, lines) in SCENES.items():
        if not set(g for g, *_ in scene).intersection(remap):
            continue
        proof = assess(after, scene, lines, items)
        assert all(check["maxDeviationOriginalPx"] < LIMIT for check in proof.values()), (scene_name, proof)
    group_rows = [
        {
            **row, "before": measure(row, before, items), "after": measure(row, after, items),
            "id": f"{row['graphics'][0]}-{row['graphics'][1]}-{'x' if row['slope'] > 0 else 'y'}",
        }
        for row in pairs
    ]
    summary = dict(Counter(r["after"]["status"] for r in group_rows))
    print(len(remap), "adjusted Graphics;", summary, flush=True)
    if not args.publish:
        return
    report_path = OUT / "map-top-edge-verification.json"
    if not remap and report_path.exists():
        previous = {row["id"]: row["after"] for row in read(report_path)["groups"]}
        current = {row["id"]: row["after"] for row in group_rows}
        if previous == current:
            return
    for g, locations in remap.items():
        update(g, entries[g], locations, items)
    for g in graphics:
        persisted = np.array(Image.open(OUT / entries[g]["channels"]["albedo"]["file"]))
        np.testing.assert_array_equal(persisted, after[g])
    write(manifest_path, manifest)
    board = example_board(group_rows, before, after, items)
    for scene_name, (scene, _) in SCENES.items():
        if set(g for g, *_ in scene).intersection(remap):
            picture(scene_name, scene, items)
    write(report_path, {
        "scope": "Observed distinct Graphic pairs with original straight outer-edge evidence. Interior detail and other joints require separate review.",
        "thresholdOriginalPx": LIMIT, "operator": "<", "comparison": board,
        "groupCount": len(group_rows), "graphicCount": len(graphics),
        "graphicsAdjusted": list(remap), "statusCounts": summary, "groups": group_rows,
    })


if __name__ == "__main__":
    main()
