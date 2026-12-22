"""V4 standalone sprites. Project PC26 coverage; distribute original RGB by visible area."""

import argparse
import json

import cv2 as cv
import numpy as np
from city import CITY as SOURCE
from city import INV, g, read
from city_cut import surfaces
from edges import anomalies, inspect_edge
from export import byte, extend, plate
from native_color import zones
from PIL import Image
from uo_extract import original

ROOT = SOURCE.with_name("relight-v4")
DST = ROOT / "candidate"
PILOT = ["1852", "13FB", "540C"]
TEST = ["18C7", "1DB8", "1E2A", "1EBC", "27B3", "3B47", "4CCF", "50C7", "5778", "1412"]
TITLE = "不列颠城 · 原画去光重建 v4 · 原色与轮廓"
Y = np.float32([0.213, 0.715, 0.072])


def coverage(raw):
    # Smooth the contour's signed transition, keeping a short subpixel feather.
    a = cv.GaussianBlur(
        raw.astype(np.float32) / 255, (0, 0), 0.85, borderType=cv.BORDER_CONSTANT
    )
    return byte(255 * np.clip((a - 0.18) / 0.64, 0, 1))


def recolor(src, hd, alpha, penalty=None):
    h, w = alpha.shape
    visible = src[:, :, 3] > 0
    base = extend(src[:, :, :3], visible)
    native = base[visible]
    target = alpha > 0
    lum = cv.resize(base.astype(np.float32) @ Y, (w, h), interpolation=cv.INTER_CUBIC)
    texture = hd.astype(np.float32) @ Y

    def z(a):
        return (a - a[target].mean()) / max(5, a[target].std())

    score = (
        0.38 * z(lum)
        + 0.95 * z(texture)
        + 0.18 * z(texture - cv.GaussianBlur(texture, (0, 0), 7))
    )[target]
    # Native dark outline pigments belong close to the new contour. Avoid
    # pooling them into broad dark regions down the middle of metal handles.
    dark = (native.max(1) <= 20).mean()
    distance = cv.distanceTransform((alpha >= 128).astype("uint8"), cv.DIST_L2, 5)
    score -= min(3.4, dark * 11) * np.exp(-distance[target] / 2.75)
    if penalty is not None:
        score -= penalty[target]
    # Assign chromatic regions by their continuous membership fields; carry
    # gray pixels separately for partial Hue. No new RGB from the key or PC26.
    region = zones(base)
    bins, count = np.unique(region[visible], return_counts=True)
    weights = alpha[target].astype(float)
    remaining = np.arange(len(weights))
    out = np.empty((len(weights), 3), np.uint8)
    for j, i in enumerate(np.argsort(count)):
        pool = native[region[visible] == bins[i]]
        field = cv.resize(
            (region == bins[i]).astype(np.float32), (w, h), interpolation=cv.INTER_CUBIC
        )
        affinity = cv.GaussianBlur(field, (0, 0), 1.35)[target]
        rank = remaining[np.argsort(-affinity[remaining], kind="stable")]
        required = weights.sum() * len(pool) / len(native)
        stop = np.searchsorted(np.cumsum(weights[rank]) - weights[rank] / 2, required)
        if j == len(count) - 1:
            stop = len(rank)
        pos, remaining = rank[:stop], rank[stop:]
        pos = pos[np.argsort(score[pos], kind="stable")]
        mass = weights[pos]
        index = ((mass.cumsum() - 0.5 * mass) * len(pool) / mass.sum()).astype(int)
        out[pos] = pool[np.argsort(pool @ Y, kind="stable")[index]]
    rgb = np.zeros((h, w, 3), np.uint8)
    rgb[target] = out
    return extend(rgb, target)


def mean(a):
    return np.average(
        a[:, :, :3].reshape(-1, 3), axis=0, weights=a[:, :, 3].ravel().astype(float)
    )


def validate(src, rgba):
    a = rgba[:, :, 3]
    native = src[:, :, 3].repeat(4, 0).repeat(4, 1)
    if a.shape != native.shape:
        raise ValueError("Canvas")

    def palette(im):
        return np.unique(
            im[:, :, :3][im[:, :, 3] > 0].astype(np.uint32) @ np.uint32([65536, 256, 1])
        )

    if not np.array_equal(palette(rgba), palette(src)):
        raise ValueError("Missing or foreign visible colors")
    err = float(abs(mean(src) - mean(rgba)).max())

    def grid(x):
        delta = np.abs(np.diff(x.astype(float), axis=0))
        return np.array([delta[3::4].sum(), delta.sum()])

    p, q = grid(a) + grid(a.T)
    if q == 0:
        raise ValueError("No contour")
    stats = {
        "nativeMean": mean(src).round(3).tolist(),
        "mean": mean(rgba).round(3).tolist(),
        "maxMeanDelta": round(err, 4),
        "soft": int(((a > 0) & (a < 255)).sum()),
        "gridPercent": round(p / q * 100, 2),
        "iou": round(
            float(np.minimum(a, native).sum() / np.maximum(a, native).sum()), 4
        ),
        "colors": len(palette(rgba)),
        "originalColors": len(palette(src)),
    }
    check = inspect_edge(rgba)
    if (
        err > 0.5
        or stats["soft"] < 10
        or p / q > 0.55
        or check["isolated"]
        or check["magenta"]
    ):
        raise ValueError((stats, check))
    return check, stats


def make(code, row, base, record):
    d = g.ensure_art_dir(ROOT / code)
    src = SOURCE / code
    layout = read(src / "layout.json")
    im, sha = original(base, code)
    assert len(layout["items"]) == 1 and sha == layout["items"][0]["mulSHA"]
    variant = "b" if code == "13FB" else record["variant"]
    g.verify_inputs(src, variant)
    im.save(ROOT / f"{code}.png")
    im.save(d / "native.png")
    hd = plate(
        d, layout, variant=variant, align=True, take_coverage=True, source_dir=src
    )
    alpha = coverage(np.array(Image.open(d / "coverage.png")))
    penalty = np.zeros_like(alpha, dtype=np.float32)
    for _ in range(10):
        rgb = recolor(np.asarray(im), hd, alpha, penalty)
        isolated = anomalies(np.dstack((rgb, alpha)))[2]
        if not isolated.any():
            break
        penalty += (
            cv.dilate(isolated.astype(np.float32), np.ones((3, 3), np.uint8)) * 0.58
        )
    mat = record["tile"]["material"]
    maps, basis = surfaces(row["name"].lower(), mat, rgb, alpha)
    # Preserve the solved colors of partially covered pixels through the atlas border.
    maps["albedo"] = np.dstack((rgb, alpha))
    assert np.array_equal(maps["faces"] > 0, alpha > 0)
    checks, stats = validate(np.array(im), maps["albedo"])
    hashes = {}
    for role, data in maps.items():
        path = DST / f"{code}-{role}.png"
        Image.fromarray(data).save(path)
        hashes[path.name] = g.sha(path.read_bytes())
    assert validate(
        np.array(im), np.asarray(Image.open(DST / f"{code}-albedo.png"))
    ) == (checks, stats)
    result = {
        "id": code,
        "name": row["name"],
        "tile": dict(record["tile"], faceNormals=basis),
        "sha256": hashes,
        "edgeChecks": checks,
        "nativeColor": stats,
        "sample": layout["items"][0],
        "variant": variant,
        "pc26": read(src / variant / "prompt.json")["prompt_id"],
        "masterSHA": g.sha((src / variant / "master.png").read_bytes()),
    }
    print(code, stats, check_summary(checks), flush=True)
    g.write(d / "record.json", result)
    return result


def check_summary(checks):
    return {k: v for k, v in checks.items() if k != "edgePixels" and v}


def main(stage):
    g.ensure_art_dir(DST)
    inv = read(INV)
    rows = {
        r["graphic"]: r
        for r in inv["scans"]["base"]["city"]["rows"]
        if r["kind"] == "static"
    }
    records = {r["id"]: r for r in read(SOURCE / "record.json")["items"]}
    if stage == "test":
        prior = read(ROOT / "pilot.json")
        assert [r["id"] for r in prior["items"]] == PILOT
        for r in prior["items"]:
            for f, h in r["sha256"].items():
                assert g.sha((DST / f).read_bytes()) == h
        items = prior["items"].copy()
    else:
        items = []
    for code in PILOT if stage == "pilot" else TEST:
        items.append(
            make(code, rows[code], g.Path(inv["inputs"]["baseMulRoot"]), records[code])
        )
    digest = g.sha(json.dumps([r["sha256"] for r in items], sort_keys=True).encode())
    g.write(
        ROOT / ("pilot.json" if stage == "pilot" else "record.json"),
        {
            "workflow": TITLE,
            "items": items,
            "assetsSHA": digest,
            "status": "pending-user-QA",
        },
    )
    g.write(
        DST / "world-statics.json", {"version": 1, "tiles": [r["tile"] for r in items]}
    )
    g.write(DST / "manifest.json", read(SOURCE / "candidate/manifest.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["pilot", "test"])
    main(parser.parse_args().stage)
