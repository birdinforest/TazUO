"""Read deposited 4× sprites against real map placements and original mating features."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from html import escape
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import assembly_review as prior

OUT = prior.OUT
SCALE = prior.SCALE
LIMIT = prior.LIMIT
REVIEW = OUT / "review/revision-3"
SNAPSHOT = REVIEW / "before"
REPORT = REVIEW / "assembly-audit.json"
STONE = {"stone wall", "stone ruins"}
AFFECTED = STONE | {"plaster wall", "archway", "wooden beam"}
LUMA = np.array([0.2126, 0.7152, 0.0722])


def fixture_id(row):
    a, b = row["graphics"]
    dx, _, _ = row["tileOffset"]
    return f"{a}-{b}-{'x' if dx else 'y'}"


def wood_features(row):
    choices = {}
    for edge in row["features"]:
        name = edge["label"]
        if name == "cap":
            choices["crown-to-plaster"] = (edge, 18)
        elif name == "foot" and "archway" not in row["names"]:
            choices["sill-to-plaster"] = (edge, 8)
    return choices


def fixtures_for(originals, items):
    legacy = {row["id"]: row for row in prior.fixtures_for(originals, items)}
    lines = prior.native_lines(originals, items)
    fixtures, other = [], []
    for row in prior.read(OUT / "map-join-leads.json")["pairs"]:
        key = fixture_id(row)
        names = set(row["names"])
        if key not in legacy and not names & AFFECTED:
            continue
        features = prior.get_pair_features(row, lines, items)
        extent = "interface"
        if "stone ruins" in names and names <= STONE:
            # These independent fragments have common base projection when their
            # alpha profiles supply evidence. A matched base is not a stone joint.
            features = prior.get_pair_features(dict(row, names=["stone wall"] * 2), lines, items)
            features = [feature for feature in features if feature["label"] == "foot"]
            extent = "footing-only"
        elif names == {"archway", "plaster wall"}:
            features = prior.get_pair_features(dict(row, names=["plaster wall"] * 2), lines, items)
            features = [feature for feature in features if feature["label"] == "cap"]
        if not features:
            extent = "adjacency-only"
        record = dict(row, id=key, features=features, extent=extent)
        if key in legacy or features or "archway" in names:
            record["legacy"] = key in legacy
            if names <= {"plaster wall", "archway"} and "plaster wall" in names:
                record["trim"] = wood_features(record)
            if extent == "footing-only":
                record["details"] = "Common native footing phase only. Irregular rock joints and edges stay independent."
            elif names <= STONE:
                record["details"] = "Matched exterior features only. Random staggered mortar and independent stone ends do not continue across this joint."
            elif names == {"archway", "plaster wall"}:
                record["details"] = "Only a source-backed common crown is measured. Keep the passage and its jamb independent."
            elif names == {"archway", "wooden beam"}:
                record["details"] = "The observed beam is spatially separate from the arch. Only adjacency can be shown."
            elif "rope" in names and not features:
                record["details"] = "The map pair is witnessed. A rope fastening point visible on both origins has not been established."
            fixtures.append(record)
        else:
            other.append(record)
    fixtures.sort(key=lambda row: (not row["legacy"], row["extent"], -row["instances"], row["id"]))
    return fixtures, other


def edge_profile(feature, index, row, pixels, items, scale, distances):
    g = row["graphics"][index]
    edge, x, _ = prior.samples(row, feature, index, items)
    x = x[x % (SCALE // scale) == 0] // (SCALE // scale)
    dx, dy, _ = row["tileOffset"] if index else (0, 0, 0)
    ox, oy = prior.pos(g, dx, dy, items)
    y = (feature["phase"] - oy + feature["slope"] * ox) * scale + feature["slope"] * x
    side = 1 if edge == "cap" else -1
    ys = y + side * distances[:, None]
    valid = np.all((0 <= ys) & (ys < pixels.shape[0]), axis=0)
    if valid.any():
        columns = np.flatnonzero(valid)
        solid = (pixels[ys[:, columns], x[columns], 3] >= 128).all(axis=0)
        valid[columns] = solid
    if not valid.any():
        return None, x[valid]
    return pixels[ys[:, valid], x[valid], :3] @ LUMA, x[valid]


def material_edge(feature, index, row, pixels, items, expected, original):
    # Source art identifies the phase and signed wood-to-plaster transition.
    offsets = np.arange(expected - 2, expected + 2)
    source, sx = edge_profile(feature, index, row, original, items, 1, offsets)
    if source is None or len(sx) < 7:
        return {"reason": "Insufficient visible original material on both sides of the edge."}
    gradient = float(np.diff(np.median(source, axis=1))[1])
    if gradient < 16:
        return {"reason": "The native phase does not show a stable wood-to-plaster boundary.",
                "sourceSignedLumaStep": round(gradient, 3)}
    distances = np.arange((expected - 2) * SCALE, (expected + 2) * SCALE + 1)
    samples, x = edge_profile(feature, index, row, pixels, items, SCALE, distances)
    if samples is None or len(x) < 7 * SCALE:
        return {"reason": "Insufficient visible HD material on both sides of the edge.",
                "sourceSignedLumaStep": round(gradient, 3)}
    positions = []
    for segment in np.array_split(samples, 2, axis=1):
        profile = np.median(segment, axis=1)
        derivative = np.diff(profile)
        peak = int(np.argmax(derivative[1:-1])) + 1
        if derivative[peak] < 9:
            return {"reason": "No reliable signed HD material transition in the original rail neighborhood.",
                    "sourceSignedLumaStep": round(gradient, 3), "hdPeakLumaStep": round(float(derivative[peak]), 3)}
        left, center, right = derivative[peak - 1:peak + 2]
        denominator = left - 2 * center + right
        delta = (left - right) / (2 * denominator) if denominator < 0 else 0
        positions.append(float((distances[peak] + 0.5 + delta) / SCALE))
    sign = 1 if feature["label"] == "cap" else -1
    return {"phaseOriginalPx": [feature["phase"] + sign * pos for pos in positions],
            "sourceSignedLumaStep": round(gradient, 3), "hdSampleColumns4x": [int(x[0]), int(x[-1]) + 1]}


def endpoint_support(row, originals, photos, items):
    """Measure an erased joint core only where both original members contribute."""
    if row["extent"] != "interface":
        return {}
    a, b = row["graphics"]
    dx, dy, _ = row["tileOffset"]
    positions = [prior.pos(a, 0, 0, items), prior.pos(b, dx, dy, items)]
    members = tuple(zip((a, b), positions))
    result = {}
    for feature in row["features"]:
        side = feature["label"]
        if side not in {"cap", "foot"}:
            continue
        slope = feature["slope"]
        spans = [(ox + span[1], ox + span[2])
                 for (_, (ox, _)), span in zip(members, feature["members"])]
        left, right = sorted(spans)
        if left[1] < right[0]:
            continue
        joint = (left[1] + right[0]) // 2
        wx = np.arange(joint - 4, joint + 5)
        sign = 1 if side == "cap" else -1
        wy = feature["phase"] + slope * wx + 3 * sign
        source_cols = np.zeros(len(wx), dtype=bool)
        deposit_cols = np.zeros((len(wx), SCALE), dtype=bool)
        sides = []
        for g, (ox, oy) in members:
            src = originals[g][..., 3] >= 128
            ix, iy = wx - ox, wy - oy
            interior = (ix >= 1) & (ix < src.shape[1] - 1) & (iy >= 1) & (iy < src.shape[0] - 1)
            dst = photos[g][..., 3] >= 128
            candidate = np.zeros_like(deposit_cols)
            original = np.zeros_like(source_cols)
            if interior.any():
                # Do not treat antialiased/silhouette-adjacent native pixels as solid geometry.
                original[interior] = np.logical_and.reduce(
                    [src[iy[interior]+off_y, ix[interior]+off_x]
                     for off_x in (-1, 0, 1) for off_y in (-1, 0, 1)])
            high_x = ix[:, None] * SCALE + np.arange(SCALE)
            high_y = (iy[:, None] * SCALE + SCALE // 2
                      + slope * (np.arange(SCALE) - SCALE // 2))
            available = (high_x >= 0) & (high_x < dst.shape[1]) & (high_y >= 0) & (high_y < dst.shape[0])
            candidate[available] = dst[high_y[available], high_x[available]]
            source_cols |= original
            deposit_cols |= candidate
            sides.append(original)
        if not all(side.any() for side in sides) or not source_cols.all():
            continue
        empty = (source_cols[:, None] & ~deposit_cols).ravel()
        cuts = np.flatnonzero(np.diff(np.r_[False, empty, False])).reshape(-1, 2)
        longest = int(max((hi - lo for lo, hi in cuts), default=0))
        result[f"{side}-connected-body"] = {
            "maxDeviationOriginalPx": longest / SCALE,
            "projectionSampleStartWorld": [int(wx[0]), int(wy[0])],
            "slope": slope,
            "spanOriginalPx": len(wx),
            "metric": "Longest transparent run on a source-opaque structural cross-section.",
        }
    return result


def passage_clearance(row, originals, photos, items):
    if row["graphics"] != ["0398", "0392"]:
        return None
    # This native patch lies inside the observed passage immediately beside
    # the surviving jamb and under the curved haunch.
    patch = (34, 40, 42, 84)
    x0, y0, x1, y1 = patch
    dx, dy, _ = row["tileOffset"]
    a, b = row["graphics"]
    ox, oy = prior.pos(a, 0, 0, items)
    bx, by = prior.pos(b, dx, dy, items)
    high = photos[a][y0*SCALE:y1*SCALE, x0*SCALE:x1*SCALE, 3] >= 128
    native_a = originals[a][y0:y1, x0:x1, 3] >= 128
    xs = np.arange(x0, x1) + ox - bx
    ys = np.arange(y0, y1) + oy - by
    w, h = items[b]["size"]
    mask_x = (xs >= 0) & (xs < w)
    mask_y = (ys >= 0) & (ys < h)
    native_b = originals[b][np.ix_(ys[mask_y], xs[mask_x])][..., 3] >= 128
    if native_a.any() or native_b.any():
        return None
    if mask_x.any() and mask_y.any():
        indices_x = (xs[mask_x, None] * SCALE + np.arange(SCALE)).ravel()
        indices_y = (ys[mask_y, None] * SCALE + np.arange(SCALE)).ravel()
        high[np.ix_(np.repeat(mask_y, SCALE), np.repeat(mask_x, SCALE))] |= (
            photos[b][np.ix_(indices_y, indices_x)][..., 3] >= 128)
    max_fill = int(high.sum(axis=1).max(initial=0)) / SCALE
    return {"maxDeviationOriginalPx": max_fill, "nativeOpeningPatch": list(patch),
            "metric": "Greatest opaque width on a tested scanline through the source-backed opening."}


def measure(row, photos, originals, items):
    if not all(g in photos for g in row["graphics"]):
        return {"status": "missing-candidate", "edges": {}}
    exterior = prior.measure(row, photos, items)
    found = exterior.get("edges", {})
    found.update(endpoint_support(row, originals, photos, items))
    clearance = passage_clearance(row, originals, photos, items)
    if clearance is not None:
        found["passage-clearance"] = clearance
    trim_missing = ["passage-clearance"] if row["graphics"] == ["0398", "0392"] and clearance is None else []
    for label, (feature, expected) in row.get("trim", {}).items():
        spans = []
        for index, g in enumerate(row["graphics"]):
            measured = material_edge(feature, index, row, photos[g], items, expected, originals[g])
            spans.append(dict(measured, graphic=g))
        measured_edge = {"sourceInsetOriginalPx": expected, "samples": spans}
        if all("phaseOriginalPx" in span for span in spans):
            values = [p for span in spans for p in span["phaseOriginalPx"]]
            measured_edge["maxDeviationOriginalPx"] = max(values) - min(values)
            sign = 1 if feature["label"] == "cap" else -1
            phase = feature["phase"] + sign * expected
            measured_edge["nominalSourcePhaseOriginalPx"] = phase
            measured_edge["maxOffsetFromNominalOriginalPx"] = max(abs(value - phase) for value in values)
        else:
            trim_missing.append(label)
        found[label] = measured_edge
    errors = [edge["maxDeviationOriginalPx"] for edge in found.values() if "maxDeviationOriginalPx" in edge]
    result = {"edges": found}
    if errors:
        result["maxDeviationOriginalPx"] = max(errors)
    if trim_missing:
        result["unmeasuredInterior"] = trim_missing
    if exterior["status"] == "review" and exterior.get("reason"):
        result["exteriorReason"] = exterior["reason"]
    if row["extent"] == "footing-only" and errors:
        status = "footing-only-offset" if max(errors) >= LIMIT else "footing-only-aligned"
    elif errors and max(errors) >= LIMIT:
        status = "measurable-over-limit"
    elif not row["features"] or trim_missing or exterior.get("reason"):
        status = "missing-evidence"
    else:
        status = "profile-edge-pass"
    return dict(result, status=status)


def write_boards(fixtures, originals, before, after, items):
    source4 = {g: Image.fromarray(im).resize((im.shape[1] * SCALE, im.shape[0] * SCALE),
                                             resample=Image.Resampling.NEAREST)
               for g, im in originals.items()}
    variants = (("UO original", source4),
                ("Previous HD", {g: Image.fromarray(im) for g, im in before.items()}),
                ("Revised HD", {g: Image.fromarray(im) for g, im in after.items()}))
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)
    pages = []
    for start in range(0, len(fixtures), 5):
        chunk = fixtures[start:start+5]
        cards = []
        for row in chunk:
            a, b = row["graphics"]
            dx, dy, _ = row["tileOffset"]
            offsets = [prior.pos(a, 0, 0, items), prior.pos(b, dx, dy, items)]
            lo = np.min(offsets, axis=0)
            hi = np.max([np.asarray(p) + items[g]["size"] for g, p in zip((a, b), offsets)], axis=0)
            width, height = ((hi - lo) * SCALE).tolist()
            col = max(width + 18, 260)
            card = Image.new("RGBA", (col * 3 + 12, height + 64), "#222c32")
            draw = ImageDraw.Draw(card)
            result = row["after"]
            error = result.get("maxDeviationOriginalPx")
            summary = "" if error is None else f" · {error:.4f} original px"
            draw.text((9, 8), f"{row['id']} · map {row['example']['map']} · {result['status']}{summary}",
                      font=font, fill="#f6edda")
            for index, (caption, photos) in enumerate(variants):
                left = index * col + 8
                draw.rectangle((left, 28, left + col - 6, height + 55), fill="#172127")
                draw.text((left + 5, 31), caption, font=font, fill="#ede9df")
                for g, p in zip((a, b), offsets):
                    if g in photos:
                        x, y = ((p - lo) * SCALE).tolist()
                        card.alpha_composite(photos[g], (left+5+x, 52+y))
            cards.append(card)
        page = Image.new("RGBA", (max(card.width for card in cards), sum(card.height for card in cards)), "#222c32")
        top = 0
        for card in cards:
            page.alpha_composite(card, (0, top))
            top += card.height
        output = REVIEW / f"assembly-{len(pages) + 1:03d}.png"
        page.save(output)
        pages.append({"file": output.relative_to(OUT).as_posix(), "fixtures": [row["id"] for row in chunk],
                      "graphics": sorted({g for row in chunk for g in row["graphics"]})})
    return pages


def write_index(report):
    total = len(report["fixtures"])
    passed = report["counts"].get("profile-edge-pass", 0)
    statuses = {
        "profile-edge-pass": "共用结构通过",
        "footing-only-aligned": "仅落脚相位对齐",
        "footing-only-offset": "独立落脚投影有偏差",
        "measurable-over-limit": "实测超差",
        "missing-evidence": "缺少足够配合证据",
        "visual-review": "数值通过，待视觉审核",
        "missing-candidate": "图片缺失",
    }
    tally = " · ".join(f"{statuses[status]} {count}" for status, count in report["counts"].items())
    body = [
        '<!doctype html><html lang="zh"><meta charset="utf-8"><title>036B–03CE 修改前后试拼</title>',
        '<style>body{background:#162026;color:#eee7db;font:16px system-ui;max-width:1200px;margin:28px auto;padding:0 16px}a{color:#b7dcf7}img{max-width:100%}details{margin:12px 0}</style>',
        '<h1>0x036B–0x03CE 修改前后试拼</h1>',
        f'<p>{total} 组对照。共用结构通过 {passed} 组，使用严格小于 0.03 个原图像素的门槛。</p>',
        f"<p>{tally}。另有 {len(report['adjacencyWithoutMeasuredMatingFeatures'])} 组只有邻接记录。</p>",
        '<p>原图、修改前、修改后使用相同的地图格位、画布挂点和比例。碎石共用落脚位与可拼装砌体分开记。原版无连续砌缝的图块保留各自石块形状。</p>',
        '<label>按物品编号筛选 <input id="filter" placeholder="例如 03C6"></label>',
        '<p><a href="../../index.html">批次总览</a> · <a href="assembly-audit.json">逐组坐标与实测记录</a></p>',
    ]
    for page in report["boards"]:
        file = escape(Path(page["file"]).name)
        caption = escape(" / ".join(page["fixtures"]))
        body.append(f'<details data-fixtures="{caption}"><summary>{caption}</summary><img src="{file}" alt="{caption}" loading="lazy"></details>')
    body.append("""<script>
        const search = document.querySelector('#filter');
        search.addEventListener('input', () => {
          const query = search.value.trim().toUpperCase().replace(/^0X/, '');
          for (const board of document.querySelectorAll('[data-fixtures]')) {
            board.hidden = !board.dataset.fixtures.includes(query);
          }
        });
        </script>""")
    (REVIEW / "assembly.html").write_text("\n".join(body) + "\n", encoding="utf-8")


def measured_candidates(manifest, candidate_path):
    photos, hashes = {}, {}
    for g, entry in manifest.items():
        if "albedo" not in entry.get("channels", {}):
            continue
        path = candidate_path(g, entry)
        if not path.is_file():
            continue
        content = path.read_bytes()
        hashes[g] = sha256(content).hexdigest()
        with Image.open(BytesIO(content)) as image:
            photos[g] = np.array(image.convert("RGBA"))
    return photos, hashes


def apply_visual_status(row, measured, entries, hashes):
    if measured["status"] == "profile-edge-pass" and any(
            entries[g]["status"] != "visual-pass" or
            hashes[g] != entries[g]["channels"]["albedo"]["sha256"] for g in row["graphics"]
    ):
        return dict(measured, status="visual-review")
    return measured


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--boards", action="store_true", help="Render comparable deposited sprites.")
    parser.add_argument("--update-pending", action="store_true", help="Replace batch assembly notes from passing tests.")
    args = parser.parse_args()
    items = prior.read(OUT / "items.json")
    entries = prior.read(OUT / "manifest.json")["items"]
    originals = {g: prior.rgba(OUT / r["source"]) for g, r in items.items()}
    fixtures, adjacency = fixtures_for(originals, items)
    old_entries = prior.read(SNAPSHOT / "manifest.json")["items"]

    def live_path(g, entry):
        return OUT / entry["channels"]["albedo"]["file"]

    def original_candidate_path(g, entry):
        return SNAPSHOT / f"{g}-albedo.png"
    photos, candidate_hashes = measured_candidates(entries, live_path)
    before, snapshot_hashes = measured_candidates(old_entries, original_candidate_path)
    for row in fixtures:
        previous = measure(row, before, originals, items)
        after = measure(row, photos, originals, items)
        row["before"] = apply_visual_status(row, previous, old_entries, snapshot_hashes)
        row["after"] = apply_visual_status(row, after, entries, candidate_hashes)
        row["albedoSha256"] = {g: candidate_hashes.get(g) for g in row["graphics"]}
        row["previousAlbedoSha256"] = {g: snapshot_hashes.get(g) for g in row["graphics"]}
    counts = dict(Counter(row["after"]["status"] for row in fixtures))
    report = {
        "thresholdOriginalPx": LIMIT, "operator": "<", "resolutionScale": SCALE,
        "scope": "Native-canvas alpha profile spread versus exact original phases. Wood-to-plaster join uses the spread between subpixel signed luma transition estimates in the two halves of each visible span. At 4× a one-pixel exterior alpha step is 0.25 original pixel. The threshold therefore requires an exact sampled exterior match. These are projected 2D measurements.",
        "projection": {"coordinates": "World-native X right, Y down",
                       "tileOffsetScreenMatrix": [[22, -22], [22, 22]],
                       "drawOrder": "First map member, then subsequent adjacent member on the same Z."},
        "fixtures": fixtures, "adjacencyWithoutMeasuredMatingFeatures": adjacency,
        "changedGraphics": sorted(g for g in candidate_hashes.keys() & snapshot_hashes.keys()
                                  if candidate_hashes[g] != snapshot_hashes[g]),
        "counts": counts, "beforeCounts": dict(Counter(row["before"]["status"] for row in fixtures)),
        "boards": write_boards(fixtures, originals, before, photos, items) if args.boards else [],
    }
    prior.write(REPORT, report)
    if args.boards:
        write_index(report)
    if args.update_pending:
        passing = {g for row in fixtures if row["after"]["status"] == "profile-edge-pass" for g in row["graphics"]}
        changed = {g for g in passing if sha256(live_path(g, entries[g]).read_bytes()).hexdigest() != candidate_hashes[g]}
        if changed:
            raise SystemExit(f"Candidates changed mid-audit: {', '.join(sorted(changed))}")
        prior.REPORT = REPORT
        prior.note_pending(fixtures)
    print("measured", len(fixtures), "map adjacency only", len(adjacency), counts)


if __name__ == "__main__":
    main()
