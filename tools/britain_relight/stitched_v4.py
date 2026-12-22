"""V4 stitched building shared-edge reconstruction and seam verification.

Preserves exact native 4x shared-seam boundaries (0.000 native px gap) across
both unit layouts and all real Britain map adjacencies, while applying smooth
PC26 anti-aliased coverage to free exterior edges and real interior cutouts.
"""

import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from city import CITY as SOURCE
from city import INV, g, read
from city_cut import surfaces
from contours import coverage, recolor
from edges import anomalies
from export import byte, plate
from PIL import Image, ImageDraw
from uo_extract import original

ROOT = SOURCE.with_name("relight-v4-stitched")
DST = ROOT / "candidate"
TITLE = "不列颠城 · 原画去光重建 v4 · 建筑拼接共边验证"

SAMPLES = [
    "014C-0152-0153",
    "05B3-05B4-05B5-05B9-05BE",
    "065E-065F-0660-0665-0666",
    "02CE-02D0-02D3-02D6-02D8",
    "086E-0870",
    "071F-074F-0782",
]

ARCH_KEYWORDS = (
    "wall",
    "roof",
    "shingle",
    "slate",
    "thatch",
    "palm",
    "tent",
    "stair",
    "step",
    "floor",
    "paver",
    "board",
    "flagstone",
    "fence",
    "gate",
    "post",
    "rail",
    "door",
    "arch",
    "pillar",
    "column",
    "window",
    "chimney",
    "fireplace",
    "bridge",
    "dock",
    "stone",
    "wood",
    "plaster",
    "brick",
    "ruin",
)


def is_arch(row):
    if row.get("category") == "建筑与铺面":
        return True
    name = (row.get("name") or "").lower()
    return any(w in name for w in ARCH_KEYWORDS)


class MapAdjacencyIndex:
    """Real Britain map static index for detecting all architectural shared seams."""

    def __init__(self, inv):
        self.base = Path(inv["inputs"]["baseMulRoot"])
        city = inv["scans"]["base"]["city"]
        self.rows = {r["graphic"]: r for r in city["rows"] if r["kind"] == "static"}
        self.arch_ids = {k for k, r in self.rows.items() if is_arch(r)}
        self._native_cache = {}
        self.by_xy = {}
        self.by_id = {}
        for k, row in self.rows.items():
            pts = row.get("placements", [])
            self.by_id[k] = pts
            if k in self.arch_ids:
                for p in pts:
                    x, y, z = p[0], p[1], p[2]
                    self.by_xy.setdefault((x, y), []).append((k, x, y, z))

    def native_alpha(self, code):
        if code not in self._native_cache:
            im, _ = original(self.base, code)
            self._native_cache[code] = np.asarray(im.getchannel("A")) > 0
        return self._native_cache[code]

    def neighbor_pairs(self, code, layout_items=None):
        """Return deduplicated (neighbor_code, dx, dy, is_front) relative to code's 1x canvas."""
        a = self.native_alpha(code)
        h, w = a.shape
        seen = set()

        def add_rel(nc, dx, dy, front):
            nh, nw = self.native_alpha(nc).shape
            if dx >= w + 1 or dy >= h + 1 or dx + nw <= -1 or dy + nh <= -1:
                return
            seen.add((nc, dx, dy, front))

        # 1. Neighbors from unit layout.json
        if layout_items:
            for i, it in enumerate(layout_items):
                if it["id"] != code:
                    continue
                ox, oy = it["offset"]
                for j, other in enumerate(layout_items):
                    if i == j:
                        continue
                    dx = other["offset"][0] - ox
                    dy = other["offset"][1] - oy
                    add_rel(other["id"], dx, dy, j > i)

        # 2. All real Britain map placements of code with immediate 3D architectural neighbors
        for p in self.by_id.get(code, []):
            px, py, pz = p[0], p[1], p[2]
            for ox_t in (-1, 0, 1):
                for oy_t in (-1, 0, 1):
                    for nc, nx, ny, nz in self.by_xy.get((px + ox_t, py + oy_t), []):
                        if nc == code and nx == px and ny == py and nz == pz:
                            continue
                        if ox_t == 0 and oy_t == 0:
                            if not (1 <= abs(nz - pz) <= 22):
                                continue
                        elif abs(ox_t) + abs(oy_t) == 1:
                            if abs(nz - pz) > 8:
                                continue
                        else:
                            if abs(nz - pz) > 4:
                                continue
                        nh, nw = self.native_alpha(nc).shape
                        dx = (nx - px - (ny - py)) * 22 - (nw // 2 - w // 2)
                        dy = (nx - px + (ny - py)) * 22 - (nz - pz) * 4 - (nh - h)
                        front = (nx + ny, nz, nc) > (px + py, pz, code)
                        add_rel(nc, dx, dy, front)
        return sorted(seen)

    def seam_mask_1x(self, code, layout_items=None):
        """Return 1x boolean mask of edge-to-edge shared-seam pixels (kissing without deep overlap)."""
        a = self.native_alpha(code)
        h, w = a.shape
        k3 = np.ones((3, 3), np.uint8)
        a_dil = cv.dilate(a.astype(np.uint8), k3) > 0
        a_ero = cv.erode(a.astype(np.uint8), k3) > 0
        inner_edge = a & ~a_ero
        outer_edge = a_dil & ~a
        seam = np.zeros((h, w), dtype=bool)
        pairs = self.neighbor_pairs(code, layout_items)
        for nc, dx, dy, _ in pairs:
            na = self.native_alpha(nc)
            nh, nw = na.shape
            # Pad by 1px on all sides so 1px-outside neighbors are handled identically
            pad = np.zeros((h + 2, w + 2), dtype=np.uint8)
            x0 = max(-1, dx)
            y0 = max(-1, dy)
            x1 = min(w + 1, dx + nw)
            y1 = min(h + 1, dy + nh)
            if x0 >= x1 or y0 >= y1:
                continue
            pad[y0 + 1 : y1 + 1, x0 + 1 : x1 + 1] = na[
                y0 - dy : y1 - dy, x0 - dx : x1 - dx
            ].astype(np.uint8)
            nb = pad[1:-1, 1:-1] > 0
            nb_touch = cv.dilate(pad, k3)[1:-1, 1:-1] > 0
            nb_deep = cv.erode(pad, np.ones((5, 5), np.uint8))[1:-1, 1:-1] > 0
            # Edge-to-edge kiss: A's inner boundary touches B without deep backing,
            # and A's outer boundary touches B so A never spills over B's seam.
            seam |= (inner_edge & nb_touch & ~nb_deep) | (outer_edge & nb)
        return seam, pairs


def build_stitched_alpha(native_1x, group_cov_crop, other_native_4x, seam_1x):
    """Fuse locked native 4x shared seams with smooth PC26 anti-aliased free exterior coverage."""
    native_4x = native_1x.repeat(4, axis=0).repeat(4, axis=1)
    h4, w4 = native_4x.shape
    native_bool = native_4x > 0
    seam_4x = seam_1x.repeat(4, axis=0).repeat(4, axis=1)

    # Gate free PC26 coverage within 2 HD px (0.5 native px) of native silhouette
    # so stray master protrusions cannot distort straight gates/eaves while 4x4 stairs smooth cleanly.
    k_allow = cv.getStructuringElement(cv.MORPH_ELLIPSE, (5, 5))
    allowed = cv.dilate(native_bool.astype(np.uint8), k_allow) > 0
    other_only = (other_native_4x > 0) & ~native_bool
    free_cov = np.where(allowed & ~other_only, group_cov_crop, 0).astype(np.float32)

    # Prevent phantom holes deep inside solid native interiors (keep real native holes open)
    k_solid = cv.getStructuringElement(cv.MORPH_ELLIPSE, (11, 11))
    deep_interior = cv.erode(native_bool.astype(np.uint8), k_solid) > 0
    free_cov = np.where(deep_interior, 255.0, free_cov)

    if not seam_4x.any():
        return byte(free_cov), np.zeros((h4, w4), dtype=bool)

    # Distance from any shared-seam pixel in HD pixels
    dist = cv.distanceTransform((~seam_4x).astype(np.uint8), cv.DIST_L2, 5)
    # Lock strictly within 4 HD px of shared seam, smoothly blend to free coverage over 4..9 HD px
    w_seam = np.clip((9.0 - dist) / 5.0, 0.0, 1.0)
    fused = w_seam * native_4x.astype(np.float32) + (1.0 - w_seam) * free_cov
    # Strictly preserve exact 255 / 0 on locked seam zone (w_seam >= 0.999)
    alpha = np.where(w_seam >= 0.999, native_4x, byte(fused)).astype(np.uint8)
    return alpha, w_seam >= 0.999


def validate_stitched(src, rgba, locked_mask):
    """Validate native palette, weighted mean, edge artifacts, and free-edge smoothing."""
    a = rgba[:, :, 3]
    native = src[:, :, 3].repeat(4, 0).repeat(4, 1)
    if a.shape != native.shape:
        raise ValueError("Canvas mismatch")

    def palette(im):
        return np.unique(
            im[:, :, :3][im[:, :, 3] > 0].astype(np.uint32) @ np.uint32([65536, 256, 1])
        )

    if not np.array_equal(palette(rgba), palette(src)):
        raise ValueError("Missing or foreign visible colors")

    def mean(im):
        return np.average(
            im[:, :, :3].reshape(-1, 3),
            axis=0,
            weights=im[:, :, 3].ravel().astype(float),
        )

    err = float(abs(mean(src) - mean(rgba)).max())

    # Check locked seam pixels match native 4x exactly (0.000 px deviation)
    seam_mismatch = int((a[locked_mask] != native[locked_mask]).sum())
    if seam_mismatch != 0:
        raise ValueError(f"Locked seam mismatch: {seam_mismatch}")

    from edges import inspect_edge

    ref_key = anomalies(src)[3].repeat(4, 0).repeat(4, 1)
    key = anomalies(rgba)[3]
    check = inspect_edge(rgba)
    check["nativePurple"] = int(ref_key.sum())
    # Allow native purple pixels (recolored strictly from src's own palette)
    native_purple_count = int(ref_key.sum())
    new_magenta = (
        max(0, int(key.sum()) - native_purple_count)
        if native_purple_count
        else int(key.sum())
    )
    check["magenta"] = new_magenta
    if err > 0.5 or check["isolated"] or check["magenta"]:
        raise ValueError((err, check))

    # Measure free-edge soft pixels (outside locked seam collar)
    soft_total = int(((a > 0) & (a < 255)).sum())
    soft_free = int((((a > 0) & (a < 255)) & ~locked_mask).sum())
    stats = {
        "nativeMean": mean(src).round(3).tolist(),
        "mean": mean(rgba).round(3).tolist(),
        "maxMeanDelta": round(err, 4),
        "soft": soft_total,
        "softFree": soft_free,
        "lockedPixels": int(locked_mask.sum()),
        "seamMismatch": seam_mismatch,
        "iou": round(
            float(np.minimum(a, native).sum() / np.maximum(a, native).sum()), 4
        ),
        "colors": len(palette(rgba)),
        "originalColors": len(palette(src)),
    }
    return check, stats


def check_pair_seams(
    code_a, rgba_a, code_b, rgba_b, nat_a_1x, nat_b_1x, dx_1x, dy_1x, b_in_front
):
    """Composite two pieces at exact map offset (dx_1x, dy_1x) and detect any seam leak."""
    ha, wa = nat_a_1x.shape
    hb, wb = nat_b_1x.shape
    min_x = min(0, dx_1x)
    min_y = min(0, dy_1x)
    max_x = max(wa, dx_1x + wb)
    max_y = max(ha, dy_1x + hb)
    W, H = (max_x - min_x) * 4, (max_y - min_y) * 4

    ax0, ay0 = (0 - min_x) * 4, (0 - min_y) * 4
    bx0, by0 = (dx_1x - min_x) * 4, (dy_1x - min_y) * 4

    na4 = np.zeros((H, W), dtype=bool)
    nb4 = np.zeros((H, W), dtype=bool)
    na4[ay0 : ay0 + ha * 4, ax0 : ax0 + wa * 4] = nat_a_1x.repeat(4, 0).repeat(4, 1)
    nb4[by0 : by0 + hb * 4, bx0 : bx0 + wb * 4] = nat_b_1x.repeat(4, 0).repeat(4, 1)

    # Interior seam zone: pixels strictly interior to native union (not outer sky silhouette)
    # and within 1 native px (4 HD px) of both A and B.
    k9 = np.ones((9, 9), np.uint8)
    touch_a = cv.dilate(na4.astype(np.uint8), k9) > 0
    touch_b = cv.dilate(nb4.astype(np.uint8), k9) > 0
    native_union = na4 | nb4
    interior_union = (
        cv.erode(native_union.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    )
    seam_zone = interior_union & touch_a & touch_b
    if not seam_zone.any():
        return 0, 0, 0.0

    va = np.zeros((H, W), dtype=np.float32)
    vb = np.zeros((H, W), dtype=np.float32)
    va[ay0 : ay0 + ha * 4, ax0 : ax0 + wa * 4] = (
        rgba_a[:, :, 3].astype(np.float32) / 255.0
    )
    vb[by0 : by0 + hb * 4, bx0 : bx0 + wb * 4] = (
        rgba_b[:, :, 3].astype(np.float32) / 255.0
    )

    # Standard src-over alpha: a_out = a_top + a_bot * (1 - a_top)
    comp = (vb + va * (1.0 - vb)) if b_in_front else (va + vb * (1.0 - va))
    leaks = seam_zone & (comp < 0.999)
    leak_count = int(leaks.sum())
    min_alpha = float(comp[seam_zone].min()) if seam_zone.any() else 1.0
    return leak_count, int(seam_zone.sum()), round(min_alpha, 4)


def make_unit(unit_key, plan, idx):
    unit = plan["units"][unit_key]
    src = SOURCE / unit_key
    d = g.ensure_art_dir(ROOT / unit_key)
    layout = read(src / "layout.json")
    prior_results = read(src / "results.json")
    variant = prior_results[0]["variant"]
    g.verify_inputs(src, variant)

    # Copy native.png for plate() alignment
    native_group = Image.open(src / "native.png")
    native_group.save(d / "native.png")

    hd_group = plate(
        d, layout, variant=variant, align=True, take_coverage=True, source_dir=src
    )
    group_cov = coverage(np.array(Image.open(d / "coverage.png")))
    W4, H4 = group_cov.shape[1], group_cov.shape[0]

    # Build per-item native 4x presence on group canvas to detect other_native_4x
    item_masks = []
    for q in layout["items"]:
        code = q["id"]
        na = idx.native_alpha(code)
        item_masks.append((q, na))

    items = []
    albedos = {}
    for code in unit["ids"]:
        copies = [i for i, (q, _) in enumerate(item_masks) if q["id"] == code]
        pick = copies[len(copies) // 2]
        q = layout["items"][pick]
        w, h = q["size"]
        ox, oy = q["offset"]
        x4, y4 = ox * 4, oy * 4

        im, sha = original(idx.base, code)
        assert sha == q["mulSHA"]
        im.save(ROOT / f"{code}.png")
        im_arr = np.asarray(im)

        # Build other_native_4x in q's local 4x canvas
        other_1x = np.zeros((h, w), dtype=bool)
        for j, (oq, ona) in enumerate(item_masks):
            if j == pick:
                continue
            dx = oq["offset"][0] - ox
            dy = oq["offset"][1] - oy
            oh, ow = ona.shape
            x0, y0 = max(0, dx), max(0, dy)
            x1, y1 = min(w, dx + ow), min(h, dy + oh)
            if x0 < x1 and y0 < y1:
                other_1x[y0:y1, x0:x1] |= ona[y0 - dy : y1 - dy, x0 - dx : x1 - dx]
        other_4x = other_1x.repeat(4, axis=0).repeat(4, axis=1)

        seam_1x, pairs = idx.seam_mask_1x(code, layout["items"])
        crop_cov = group_cov[y4 : y4 + h * 4, x4 : x4 + w * 4]
        crop_hd = hd_group[y4 : y4 + h * 4, x4 : x4 + w * 4]
        alpha, locked_mask = build_stitched_alpha(
            im_arr[:, :, 3], crop_cov, other_4x, seam_1x
        )

        # v4 native palette recolor with isolated bright-spot suppression
        penalty = np.zeros_like(alpha, dtype=np.float32)
        for _ in range(10):
            rgb = recolor(im_arr, crop_hd, alpha, penalty)
            isolated = anomalies(np.dstack((rgb, alpha)))[2]
            if not isolated.any():
                break
            penalty += (
                cv.dilate(isolated.astype(np.float32), np.ones((3, 3), np.uint8)) * 0.58
            )

        name = idx.rows[code]["name"].lower()
        mat = unit["material"]
        channels, basis = surfaces(name, mat, rgb, alpha)
        channels["albedo"] = np.dstack((rgb, alpha))
        assert np.array_equal(channels["faces"] > 0, alpha > 0)
        assert (
            np.max(abs(np.linalg.norm(channels["normal"] / 127.5 - 1, axis=2) - 1))
            < 0.008
        )

        checks, stats = validate_stitched(im_arr, channels["albedo"], locked_mask)
        tile = {
            "kind": "static",
            "graphic": int(code, 16),
            "width": w,
            "height": h,
            "scale": 4,
            "material": mat,
            "anchor": [22 - w // 2, 44 - h],
            "faceNormals": basis,
        }
        hashes = {}
        for role, data in channels.items():
            out_path = DST / f"{code}-{role}.png"
            Image.fromarray(data).save(out_path)
            hashes[out_path.name] = g.sha(out_path.read_bytes())
            tile["occlusion" if role == "ao" else role] = out_path.name

        albedos[code] = channels["albedo"]
        item = {
            "id": code,
            "group": unit_key,
            "name": idx.rows[code]["name"],
            "tile": tile,
            "sha256": hashes,
            "edgeChecks": checks,
            "nativeColor": stats,
            "sample": q,
            "variant": variant,
            "pc26": read(src / variant / "prompt.json")["prompt_id"],
            "masterSHA": g.sha((src / variant / "master.png").read_bytes()),
            "mapNeighborPairs": len(pairs),
        }
        items.append(item)
        print(
            f"  {code} ({idx.rows[code]['name']}): delta={stats['maxMeanDelta']} "
            f"soft={stats['soft']} freeSoft={stats['softFree']} locked={stats['lockedPixels']} "
            f"pairs={len(pairs)}",
            flush=True,
        )

    # Reassemble whole group on dark, light, and magenta-check backgrounds to audit zero seam leaks
    board_v4 = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
    board_v3 = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
    board_nat = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
    for q in layout["items"]:
        code = q["id"]
        pos = (q["offset"][0] * 4, q["offset"][1] * 4)
        nat_im, _ = original(idx.base, code)
        nat_4x = nat_im.resize(
            (q["size"][0] * 4, q["size"][1] * 4), Image.Resampling.NEAREST
        )
        board_nat.alpha_composite(nat_4x, pos)
        if code in albedos:
            v4_im = Image.open(DST / f"{code}-albedo.png")
            v3_im = Image.open(SOURCE / "candidate" / f"{code}-albedo.png")
            board_v4.alpha_composite(v4_im, pos)
            board_v3.alpha_composite(v3_im, pos)
        else:
            board_v4.alpha_composite(nat_4x, pos)
            board_v3.alpha_composite(nat_4x, pos)
    board_v4.save(d / "reassembled-v4.png")

    # Measure layout-level seam leaks AND real-map all-pair seam leaks!
    pair_checks = []
    total_leaks = 0
    for code in unit["ids"]:
        pairs = idx.neighbor_pairs(code, layout["items"])
        nat_a = idx.native_alpha(code)
        for nc, dx, dy, front in pairs:
            nat_b = idx.native_alpha(nc)
            if nc in albedos:
                rgba_b = albedos[nc]
            else:
                nb_im, _ = original(idx.base, nc)
                rgba_b = np.asarray(
                    nb_im.resize(
                        (nb_im.width * 4, nb_im.height * 4), Image.Resampling.NEAREST
                    )
                )
            leaks, zone_px, min_a = check_pair_seams(
                code, albedos[code], nc, rgba_b, nat_a, nat_b, dx, dy, front
            )
            if zone_px > 0:
                total_leaks += leaks
                pair_checks.append(
                    {
                        "a": code,
                        "b": nc,
                        "dx": dx,
                        "dy": dy,
                        "bInFront": front,
                        "seamPixels": zone_px,
                        "leaks": leaks,
                        "minAlpha": min_a,
                    }
                )

    # Save side-by-side comparison sheet: Native | v3 | v4 on dark, light, and neon-magenta (seam leak detector!)
    pad = 8
    sheet = Image.new("RGB", (W4 * 3 + pad * 4, H4 * 3 + pad * 4 + 26), "#1c1f26")
    draw = ImageDraw.Draw(sheet)
    for col, (label, im) in enumerate(
        [("Native 4x", board_nat), ("v3 Locked", board_v3), ("v4 Stitched", board_v4)]
    ):
        x = pad + col * (W4 + pad)
        draw.text((x, 6), f"{unit_key}  {label}", fill="white")
        for row_i, bg in enumerate(["#141c26", "#eeeade", "#ff00ff"]):
            y = 26 + pad + row_i * (H4 + pad)
            draw.rectangle((x, y, x + W4 - 1, y + H4 - 1), fill=bg)
            sheet.paste(im, (x, y), im)
    sheet.save(d / "seam-proof.png")

    summary = {
        "unit": unit_key,
        "material": unit["material"],
        "ids": unit["ids"],
        "pairsChecked": len(pair_checks),
        "totalSeamLeaks": total_leaks,
        "minSeamAlpha": min((p["minAlpha"] for p in pair_checks), default=1.0),
        "items": items,
    }
    g.write(d / "summary.json", summary)
    print(
        f"UNIT {unit_key}: pairsChecked={len(pair_checks)} totalSeamLeaks={total_leaks} "
        f"minSeamAlpha={summary['minSeamAlpha']}",
        flush=True,
    )
    assert total_leaks == 0, f"Seam leaks found in {unit_key}: {total_leaks}"
    return items, summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("units", nargs="*")
    args = parser.parse_args()
    g.ensure_art_dir(DST)
    inv = read(INV)
    plan = read(SOURCE / "plan.json")
    idx = MapAdjacencyIndex(inv)
    targets = args.units or SAMPLES
    all_items = []
    summaries = []
    for u in targets:
        items, summary = make_unit(u, plan, idx)
        all_items.extend(items)
        summaries.append(summary)
    digest = g.sha(
        json.dumps([r["sha256"] for r in all_items], sort_keys=True).encode()
    )
    g.write(
        DST / "world-statics.json",
        {"version": 1, "tiles": [r["tile"] for r in all_items]},
    )
    g.write(DST / "manifest.json", read(SOURCE / "candidate/manifest.json"))
    g.write(
        ROOT / "record.json",
        {
            "workflow": TITLE,
            "items": all_items,
            "summaries": summaries,
            "manifestSHA": g.sha((DST / "world-statics.json").read_bytes()),
            "assetsSHA": digest,
            "status": "verified-stitched-pilot",
        },
    )
    print(
        f"DONE: {len(all_items)} items across {len(summaries)} stitched units, 0 seam leaks."
    )


if __name__ == "__main__":
    main()
