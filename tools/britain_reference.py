"""Audit Britain static IDs and prepare scene references. No queue writes or inference."""

import argparse
import base64
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import hd_static_queue as registry
import numpy as np
import uo_comfy_ids as batch
from art_storage import ensure_art_dir
from PIL import Image
from uo_extract import original, placements

ROOT = batch.ROOT
CITY = ROOT / "art/item/britain-city-production"
INVENTORY = ROOT / "art/item/britain-hd-inventory/inventory.json"
MAPS = ("albedo", "normal", "roughness", "occlusion", "faces")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def png_size(path):
    with Image.open(path) as image:
        return image.size


def registered_issues(rows):
    issues = {}
    for tile in registry.load_manifest_statics():
        code = f"{tile['graphic']:04X}"
        if code not in rows:
            continue
        errors = []
        if tile.get("scale") != 4:
            errors.append("scale")
        for name in MAPS:
            try:
                if png_size(registry.MANIFEST.parent / tile[name]) != (
                    4 * tile["width"],
                    4 * tile["height"],
                ):
                    errors.append(name)
            except (KeyError, OSError, TypeError):
                errors.append(name)
        if errors:
            issues[code] = errors
    return issues


def queue_history():
    history = defaultdict(list)
    for path in sorted(batch.OUT.glob("queue-*/queue.json")):
        queue = batch.read(path)
        for unit in queue["units"].values():
            for code in unit["ids"]:
                history[code].append(
                    {
                        "queue": path.parent.name,
                        "stage": unit["stage"],
                        "members": unit["ids"],
                        "source": unit.get("selected") or unit.get("source"),
                        "reason": unit.get("failureReason"),
                    }
                )
    return history


def scan(online):
    if not batch.city_all():
        raise ValueError("Run with UO_CITY_ALL=1 to include all city families")
    base, rows, audit = batch.inventory()
    city = batch.read(INVENTORY)["scans"]["base"]["city"]
    # Re-read the MUL. Server placements are the inventory snapshot, not a live save.
    server = [
        [k, *t[:4]]
        for k, row in rows.items()
        for t in row["placements"]
        if "server" in t[4]
    ]
    actual = placements(
        base, set(rows), {"mask": city["maskInclusiveIntervalsByY"], "server": server}
    )
    if online:
        from uo_backlog import live_ids

        review = live_ids()
    else:
        review = None
    authored = {f"{n:04X}" for n in registry.load_authored()}
    history = queue_history()
    with (CITY / "order/held.csv").open(encoding="utf-8-sig") as f:
        held = {r["ID"].removeprefix("0x"): r["理由"] for r in csv.DictReader(f)}
    groups = {c: group for group in batch.FAMILIES for c in group}
    records = {}
    for k in audit["ids"]:
        im, sha = original(base, k)
        row = rows[k]
        near = {
            name: sum(max(abs(x - a), abs(y - b)) <= 10 for x, y, *_ in actual[k])
            for name, a, b in [("dock", 3038, 996), ("plaza", 2999, 1017)]
        }
        mismatch = sorted(row["placements"]) != sorted(actual[k])
        if not im.getbbox() or k in authored or mismatch:
            route = "核实透明、登记或摆位差异"
        elif review is not None and k in review:
            route = "复查审核或失败项目"
        elif history[k]:
            route = "复查已有队列"
        elif k in held or row["assets"]:
            route = "复查暂缓或库存候选"
        else:
            route = "待查拼接与历史"
        records[k] = {
            "name": row["name"],
            "category": row["category"],
            "route": route,
            "near": near,
            "placements": actual[k],
            "changed": mismatch,
            "held": held.get(k),
            "group": groups.get(k),
            "pc15": None if review is None else k in review,
            "history": history[k],
            "nativeSize": im.size,
            "bounds": im.getbbox(),
            "mulSHA256": sha,
        }
    return base, {
        "scope": audit["scope"],
        "inventorySHA256": digest(INVENTORY),
        "total": audit["total"],
        "registered": audit["registered"],
        "pending": len(records),
        "issues": registered_issues(rows),
        "registryOnly": audit["registryWithoutRuntime"],
        "runtimeOnly": audit["runtimeWithoutRegistry"],
        "localReview": audit["review"],
        "pc15": None if review is None else len(review & records.keys()),
        "queued": sum(bool(r["history"]) for r in records.values()),
        "categories": Counter(r["category"] for r in records.values()),
        "routes": Counter(r["route"] for r in records.values()),
        "records": records,
    }


def match(scene, records):
    if scene["map"] != 1 or scene["zoom"] <= 0:
        raise ValueError("Expected map 1, positive zoom and standard isometric view")
    files = {}
    for key in ("concept", "live"):
        path = ROOT / Path(scene[key]).expanduser()
        if list(png_size(path)) != scene[key + "Size"]:
            raise ValueError("Scene dimensions changed: " + key)
        files[key] = path
    live = np.array(scene["liveAnchors"], dtype=float)
    ref = np.array(scene["conceptAnchors"], dtype=float)
    x = np.c_[live, np.ones(len(live))]
    if len(live) < 4 or live.shape != ref.shape or np.linalg.matrix_rank(x) != 3:
        raise ValueError("At least four matched non-collinear points required")
    matrix = np.linalg.lstsq(x, ref, rcond=None)[0]
    err = np.linalg.norm(x @ matrix - ref, axis=1)
    cx, cy, cz = scene["center"]
    crops = []
    for target in scene["targets"]:
        code = target["graphic"]
        r = records[code]
        loc = target["placement"]
        if (
            not any(t[:4] == loc for t in r["placements"])
            or r["changed"]
            or not r["bounds"]
        ):
            raise ValueError(f"{code} placement or source must be verified")
        dx, dy, dz = np.subtract(loc[:3], [cx, cy, cz])
        anchor = (
            np.array(scene["liveSize"]) / 2
            + np.array([22 * (dx - dy), 22 * (dx + dy) - 4 * dz]) / scene["zoom"]
        )
        w, h = r["nativeSize"]
        l, t, right, bottom = r["bounds"]
        box = np.array([[l, t], [right, t], [right, bottom], [l, bottom]])
        pixel = anchor + (box - [w // 2, h - 22]) / scene["zoom"]
        projected = np.c_[pixel, np.ones(4)] @ matrix
        entry = {
            "graphic": code,
            "placement": loc,
            "targetSize": [4 * w, 4 * h],
            "visibleWidth4x": 4 * (right - l),
            "referenceWidth": round(float(np.ptp(projected[:, 0])), 2),
        }
        for key, points, scale in [
            ("live", pixel, 1 / np.linalg.norm(matrix[0])),
            ("concept", projected, 1),
        ]:
            size = np.array(scene[key + "Size"])
            if (points.min(0) < 0).any() or (points.max(0) > size).any():
                raise ValueError(f"{code} outside {key}")
            pad = math.ceil(scale * target["padding"])
            lo = np.maximum(0, np.floor(points.min(0)) - pad)
            hi = np.minimum(size, np.ceil(points.max(0)) + pad)
            entry[key] = np.r_[lo, hi].astype(int).tolist()
        crops.append(entry)
    return files, {
        "scene": scene,
        "hashes": {k: digest(p) for k, p in files.items()},
        "liveToConcept": matrix.tolist(),
        "errors": err.tolist(),
        "crops": crops,
    }


def report(out, summary, result):
    def url(path):
        return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()

    examples = []
    if result:
        for n, (entry, target) in enumerate(
            zip(result["crops"], result["scene"]["targets"], strict=True)
        ):
            code = entry["graphic"]
            folder = out / f"{n:03d}-{code}"
            samples = [
                ("原画参考区", "concept-reference"),
                ("实机参考区", "live-reference"),
                ("MUL 轮廓", "native"),
            ]
            groups = [
                {
                    "title": "同场景核对",
                    "images": [
                        (name, url(folder / (key + ".png"))) for name, key in samples
                    ],
                }
            ]
            if target.get("exampleQueue"):
                job = next(
                    (
                        item
                        for item in summary["records"][code]["history"]
                        if item["queue"] == target["exampleQueue"]
                    ),
                    None,
                )
                if job and job["source"]:
                    root = batch.OUT / job["queue"]
                    source = root / job["source"] / "sprites/4x"
                    images = []
                    if not source.resolve().is_relative_to(root.resolve()):
                        raise ValueError("Candidate outside queue")
                    for label, suffix in [
                        ("底色", ""),
                        ("法线", "-normal"),
                        ("粗糙度", "-roughness"),
                        ("AO", "-ao"),
                        ("面向", "-faces"),
                    ]:
                        file = source / (code + suffix + ".png")
                        if (
                            file.is_file()
                            and list(png_size(file)) == entry["targetSize"]
                        ):
                            images.append((label, url(file)))
                    if len(images) == 5:
                        groups.append(
                            {
                                "title": "历史候选五通道 · " + job["stage"],
                                "images": images,
                                "note": job["queue"] + " / " + job["source"],
                            }
                        )
            examples.append(
                dict(
                    **entry,
                    error=max(result["errors"]),
                    groups=groups,
                    note=target.get("note", "请人工核对单件身份与遮挡。"),
                )
            )
    payload = json.dumps(
        dict(**summary, examples=examples), ensure_ascii=False, allow_nan=False
    ).replace("<", r"\u003c")
    template = Path(__file__).with_suffix(".html").read_text()
    (out / "index.html").write_text(template.replace("__DATA__", payload))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pc15",
        action="store_true",
        help="also read existing review and failure projects",
    )
    parser.add_argument("--scene", type=Path)
    parser.add_argument("--save", help="new snapshot name under placement/ on T5")
    args = parser.parse_args()
    base, summary = scan(args.pc15)
    print(
        json.dumps(
            {k: v for k, v in summary.items() if k != "records"}, ensure_ascii=False
        )
    )
    if args.scene:
        paths, result = match(batch.read(args.scene), summary["records"])
        print("max residual", max(result["errors"]), result["crops"])
    if not args.save:
        return
    if not args.save.isascii() or not args.save.replace("-", "").isalnum():
        parser.error("Use an ASCII alphanumeric snapshot name with optional hyphens")
    out = ensure_art_dir(CITY / "placement") / ("reference-" + args.save)
    out.mkdir(exist_ok=False)
    batch.write(out / "audit.json", summary)
    with (out / "ids.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Graphic",
                "名称",
                "分类",
                "路线",
                "码头附近",
                "广场附近",
                "城内实例",
                "PC15记录",
                "队列阶段",
                "暂缓说明",
            ]
        )
        for code, r in summary["records"].items():
            writer.writerow(
                [
                    "0x" + code,
                    r["name"],
                    r["category"],
                    r["route"],
                    r["near"]["dock"],
                    r["near"]["plaza"],
                    len(r["placements"]),
                    r["pc15"],
                    " | ".join(a["queue"] + ":" + a["stage"] for a in r["history"]),
                    r["held"],
                ]
            )
    if args.scene:
        batch.write(out / "registration.json", result)
        for n, entry in enumerate(result["crops"]):
            code = entry["graphic"]
            folder = out / f"{n:03d}-{code}"
            folder.mkdir()
            original(base, code)[0].save(folder / "native.png")
            for key, path in paths.items():
                with Image.open(path) as im:
                    im.crop(entry[key]).save(folder / (key + "-reference.png"))
    report(out, summary, result if args.scene else None)
    print(out)


if __name__ == "__main__":
    main()
