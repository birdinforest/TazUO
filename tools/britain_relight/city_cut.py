"""Cut city masters, reconstruct the five channels and verify complete packs."""

import argparse
import json

import cv2 as cv
import numpy as np
from city import CITY, INV, TECH, g, read
from edges import anomalies, inspect_edge
from export import byte, extend, maps, plate
from PIL import Image
from uo_extract import original

DST = CITY / "candidate"


def clean(rgb, alpha):
    # Repair isolated edge spikes with local interior pigment before deriving relief.
    for _ in range(5):
        _, _, spike, key = anomalies(np.dstack((rgb, alpha)))
        reject = spike | key
        if not reject.any():
            break
        valid = (alpha >= 128) & ~reject
        rgb = np.where(reject[:, :, None], extend(rgb, valid), rgb)
        if spike.any():
            rgb[spike] = np.minimum(rgb[spike], cv.medianBlur(rgb, 5)[spike])
    return rgb


def surfaces(name, mat, rgb, alpha):
    if mat == "technical":
        blank = np.zeros_like(alpha)
        return {
            "albedo": np.dstack([rgb, alpha]),
            "faces": (alpha > 0).astype(np.uint8) * 85,
            "normal": np.stack([blank + 128, blank + 128, blank + 255], 2),
            "roughness": blank + 255,
            "ao": blank + 255,
        }, [[0, 0, 1]]
    kind = (
        "roof"
        if "roof" in name or "shingle" in name
        else "stone"
        if "wall" in name and mat == "stone"
        else "barrel"
        if "barrel" in name
        else "cart"
        if "cart" in name
        else "detail"
    )
    channels, basis = maps(kind, clean(rgb, alpha), alpha)
    if mat == "metal":
        shiny = (rgb.max(2) - rgb.min(2)) < 26
        rough = channels["roughness"]
        rough[(alpha > 0) & shiny] = byte(rough[(alpha > 0) & shiny] * 0.60)
    if mat == "cloth" or mat == "straw":
        channels["roughness"][alpha > 0] = 224
    if name in ["stone pavers", "wooden boards", "floor tile", "flagstones", "ground"]:
        basis = [[0, 0, 1]]
    if mat == "water":
        channels["roughness"][alpha > 0] = 80
    return channels, basis


def save(code, mat, channels, basis):
    h, w = channels["ao"].shape
    assert h % 4 == w % 4 == 0
    checks = inspect_edge(channels["albedo"])
    if checks["isolated"] or checks["magenta"]:
        raise ValueError(f"{code} edge: {checks}")
    assert np.all((channels["faces"] == 0) == (channels["albedo"][:, :, 3] == 0))
    assert (
        np.max(abs(np.linalg.norm(channels["normal"] / 127.5 - 1, axis=2) - 1)) < 0.008
    )
    tile = {
        "kind": "static",
        "graphic": int(code, 16),
        "width": w // 4,
        "height": h // 4,
        "scale": 4,
        "material": mat,
        "anchor": [22 - w // 8, 44 - h // 4],
        "faceNormals": basis,
    }
    hashes = {}
    for k, a in channels.items():
        file = DST / f"{code}-{k}.png"
        Image.fromarray(a).save(file)
        hashes[file.name] = g.sha(file.read_bytes())
        tile["occlusion" if k == "ao" else k] = file.name
    return {"id": code, "tile": tile, "sha256": hashes, "edgeChecks": checks}


def cut(k, unit, rows, variant):
    d = CITY / k
    layout = read(d / "layout.json")
    g.verify_inputs(d, variant)
    master = d / variant / "master.png"
    grouped = len(layout["items"]) > 1
    first = rows[unit["ids"][0]]
    lock = grouped or first["category"] == "建筑与铺面" or first["name"] == "ground"
    rgb = plate(d, layout, variant=variant, align=True, take_coverage=not lock)
    native = (
        Image.open(d / "native.png")
        .getchannel("A")
        .resize((rgb.shape[1], rgb.shape[0]), Image.Resampling.NEAREST)
    )
    source = np.asarray(Image.open(d / "source-alpha.png"))
    image = Image.open(d / "unlit-4x.png")
    # Registration metric is measured on the model's silhouette before cutting.
    mask = source > 127
    xx, yy, ww, hh = cv.boundingRect(mask.astype("uint8"))
    raw = (
        cv.resize(
            source[yy : yy + hh, xx : xx + ww],
            tuple((layout["rect"][j + 2] - layout["rect"][j]) * 4 for j in (0, 1)),
            interpolation=cv.INTER_AREA,
        )
        > 127
    )
    x, y, x1, y1 = [v * 4 for v in layout["rect"]]
    desired = np.asarray(native)[y:y1, x:x1] > 127
    iou = float((raw & desired).sum() / (raw | desired).sum())
    if not lock and iou < 0.66:
        lock = True
    items = []
    for code in unit["ids"]:
        copies = [p for p in layout["items"] if p["id"] == code]
        q = copies[len(copies) // 2]
        w, h = q["size"]
        x, y = [v * 4 for v in q["offset"]]
        full = np.asarray(
            Image.open(CITY / (code + ".png"))
            .getchannel("A")
            .resize((w * 4, h * 4), Image.Resampling.NEAREST)
        )
        alpha = full if lock else np.asarray(image.getchannel("A"))
        img = rgb[y : y + h * 4, x : x + w * 4]
        name = rows[code]["name"].lower()
        channels, basis = surfaces(name, unit["material"], img, alpha)
        item = save(code, unit["material"], channels, basis)
        item.update(
            group=k,
            sample=q,
            variant=variant,
            pc26=read(d / variant / "prompt.json")["prompt_id"],
            masterSHA=g.sha(master.read_bytes()),
            projectionIoU=round(iou, 4),
            locked=lock,
            crop=unit["box"],
            refSHA=layout["refSHA"],
        )
        items.append(item)
    board = Image.new("RGBA", native.size)
    for q in layout["items"]:
        code = q["id"]
        im = (
            Image.open(DST / f"{code}-albedo.png")
            if code in unit["ids"]
            else Image.open(CITY / (code + ".png")).resize(
                tuple(v * 4 for v in q["size"]), Image.Resampling.NEAREST
            )
        )
        board.alpha_composite(im, tuple(v * 4 for v in q["offset"]))
    if lock:
        assert np.array_equal(np.asarray(native), np.asarray(board.getchannel("A")))
    board.save(d / "reassembled.png")
    g.write(d / "results.json", items)
    return items


def masks(base, rows):
    for code in sorted(TECH):
        im, sha = original(base, code)
        im.save(CITY / (code + ".png"))
        frame = np.array(
            im.resize(tuple(v * 4 for v in im.size), Image.Resampling.NEAREST)
        )
        item = save(
            code,
            "detail",
            *surfaces("mask", "technical", frame[:, :, :3], frame[:, :, 3]),
        )
        item.update(
            group=code,
            technical=True,
            source=sha,
            locked=True,
            sample={"xyzHue": rows[code]["placements"][0][:4]},
        )
        yield item


def main():
    p = argparse.ArgumentParser()
    p.add_argument("groups", nargs="*")
    p.add_argument("--variant", default="b")
    p.add_argument("--partial", action="store_true")
    args = p.parse_args()
    plan = read(CITY / "plan.json")
    g.ensure_art_dir(DST)
    inv = read(INV)
    rows = {
        r["graphic"]: r
        for r in inv["scans"]["base"]["city"]["rows"]
        if r["kind"] == "static"
    }
    errors = {}
    allitems = list(masks(g.Path(inv["inputs"]["baseMulRoot"]), rows))
    for k, u in plan["units"].items():
        d = CITY / k
        if (d / "results.json").exists() and k not in args.groups:
            allitems.extend(read(d / "results.json"))
            continue
        if not (d / args.variant / "master.png").is_file():
            continue
        try:
            allitems.extend(cut(k, u, rows, args.variant))
        except (
            OSError,
            RuntimeError,
            ValueError,
            KeyError,
            AssertionError,
            cv.error,
        ) as e:
            errors[k] = repr(e)
            print("failed", k, repr(e), flush=True)
    missing = sorted(set(plan["ids"]) - {r["id"] for r in allitems})
    g.write(
        CITY / "cut-status.json",
        {
            "count": len(allitems),
            "errors": errors,
            "missing": missing,
            "low": {
                r["group"]: r["projectionIoU"]
                for r in allitems
                if r.get("projectionIoU", 1) < 0.59
            },
        },
    )
    print(
        "cut",
        len(allitems),
        "unprocessed",
        len(missing),
        "errors",
        len(errors),
        flush=True,
    )
    if args.partial:
        return
    if missing or errors or len(allitems) != len(plan["ids"]):
        raise SystemExit("Incomplete")
    for row in allitems:
        for file, sha in row["sha256"].items():
            if g.sha((DST / file).read_bytes()) != sha:
                raise ValueError(file)
    g.write(
        DST / "world-statics.json",
        {"version": 1, "tiles": [r["tile"] for r in allitems]},
    )
    g.write(
        DST / "manifest.json",
        {
            "version": 1,
            "map": 0,
            "period": 4,
            "bounds": [6888, 180, 6959, 259],
            "materials": {},
            "tiles": [],
        },
    )
    g.write(
        CITY / "record.json",
        {
            "workflow": "原画去光重建 v2",
            "status": "pending-user-QA",
            "items": allitems,
            "manifestSHA": g.sha((DST / "world-statics.json").read_bytes()),
            "assetsSHA": g.sha(
                json.dumps([r["sha256"] for r in allitems], sort_keys=True).encode()
            ),
        },
    )


if __name__ == "__main__":
    main()
