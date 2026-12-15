#!/usr/bin/env python3
"""Build, verify and register the next 100 Three.js item candidates."""
import argparse
from collections import Counter
import csv
import fcntl
import importlib.util
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from glb import checksum, describe, read_glb, write_glb
from model_registry import ROOT, json_out, queue, read_registry, register

SPEC = json.loads((HERE / "spec.json").read_text())
OUT = ROOT / "art/item"
PACKAGE = OUT / SPEC["assetVersion"]
FIRST_BATCH = OUT / "first-five-v1"
STATES = ("new", "aged")


def schedule(check_queue):
    classification = {}
    for group in SPEC["groups"]:
        for graphic in group["ids"].split():
            if graphic in classification:
                raise ValueError(f"Duplicate classification for {graphic}")
            classification[graphic] = {k: group[k] for k in ("family", "role", "axis")}
    if len(classification) != 100 or min(classification) != SPEC["first"] or max(classification) != SPEC["last"]:
        raise ValueError("Expected the next 100 selected Graphic IDs")
    if check_queue:
        with (OUT / "pending.csv").open(encoding="utf-8-sig", newline="") as stream:
            pending = [row["key"] for row in csv.DictReader(stream) if row["status"] == "pending"][:100]
        if pending != ["item:" + graphic for graphic in sorted(classification)]:
            raise ValueError("The first 100 pending items differ from this batch's Graphic IDs")
    items = {}
    with (OUT / "items.jsonl").open(encoding="utf-8") as stream:
        for row in map(json.loads, stream):
            graphic = row["graphic"]
            if graphic in classification:
                tiles = row["tiledata"]
                items[graphic] = {**classification[graphic], "graphic": graphic, "key": row["key"],
                                  "name": row["name"], "heightZ": tiles["heightZ"], "flags": tiles["flags"],
                                  "originalArt": row["originalArt"]}
    if items.keys() != classification.keys():
        raise ValueError("Selected Graphics missing from ordinary item catalogue")
    return [items[graphic] for graphic in sorted(items)]


def bake():
    location = HERE.parent / "first-five/bake.py"
    loader = importlib.util.spec_from_file_location("bake_first_five", location)
    baker = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(baker)
    baker.DESTINATION = PACKAGE / "textures"
    baker.SPEC = {"materials": SPEC["palette"], "lod": SPEC["lod"]}
    baker.bake()


def write_textured(path, document, binary, item, lod, condition, texture_cache):
    payload = bytearray(binary)
    used = {}
    document["nodes"][document["scenes"][0]["nodes"][0]]["extras"]["condition"] = condition

    def embedded(base, channel):
        texture_dir = FIRST_BATCH if item["family"] == "ankh" or base == "bronze" else PACKAGE
        source = texture_dir / "textures" / lod / f"{base}-{condition}-{channel}.png"
        if source in used:
            return {"index": used[source]}
        if source not in texture_cache:
            texture_cache[source] = source.read_bytes()
        png = texture_cache[source]
        size = SPEC["lod"][lod]["texturePx"]
        if not png.startswith(b"\x89PNG") or unpack_from(">II", png, 16) != (size, size):
            raise ValueError(f"{source.name}: invalid texture tier")
        payload.extend(b"\0" * (-len(payload) % 4))
        views = document["bufferViews"]
        images = document.setdefault("images", [])
        textures = document.setdefault("textures", [])
        images.append({"name": source.stem, "mimeType": "image/png", "bufferView": len(views)})
        views.append({"buffer": 0, "byteOffset": len(payload), "byteLength": len(png)})
        payload.extend(png)
        textures.append({"source": len(images) - 1, "sampler": 0})
        used[source] = len(textures) - 1
        return {"index": used[source]}

    for material in document["materials"]:
        material["name"] = material["name"].replace("-new", "-" + condition)
        base = material.get("extras", {}).get("pbrKey")
        if not base:
            continue
        pbr = material["pbrMetallicRoughness"]
        pbr.update(baseColorTexture=embedded(base, "albedo"), roughnessFactor=1, metallicFactor=1,
                   metallicRoughnessTexture=embedded(base, "orm"))
        material["normalTexture"] = embedded(base, "normal")
        material["occlusionTexture"] = {**embedded(base, "orm"), "strength": .89}
    if used:
        document["samplers"] = [{"wrapS": 10497, "wrapT": 10497, "magFilter": 9729, "minFilter": 9987}]
    document["buffers"][0]["byteLength"] = len(payload)
    write_glb(path, document, payload)
    return len(used)


def audit_geometry(document, item):
    result = describe(document)
    position_accessors = document["accessors"]
    triangles = sum(position_accessors[p.get("indices", p["attributes"]["POSITION"])]["count"] // 3
                    for mesh in document["meshes"] for p in mesh["primitives"])
    bounds = result["boundsM"]
    min_x, min_y, min_z = bounds["min"]
    max_x, max_y, max_z = bounds["max"]
    if not all(-.86 <= value <= .87 for value in (min_x, min_z, max_x, max_z)):
        raise ValueError(f"{item['graphic']}: model extends beyond tile envelope")
    height = item["heightZ"] * .126
    if min_y < -.015 or max_y <= 0 or abs(max_y - height) > .17:
        raise ValueError(f"{item['graphic']}: height {max_y} differs from tile height {height}")
    if item["role"] != "arch-head" and min_y > .03:
        raise ValueError(f"{item['graphic']}: grounding failed")
    return bounds, triangles


def make_variants(items, staging):
    schedule_path = staging / "schedule.json"
    json_out(schedule_path, items)
    geometry = staging / "geometry"
    output = staging / "variants"
    output.mkdir()
    subprocess.run(["node", str(HERE / "export-geometry.mjs"), str(schedule_path), str(geometry)],
                   cwd=ROOT, check=True)
    cache = {}
    entries = {}
    for index, item in enumerate(items, 1):
        graphic = item["graphic"]
        entry = entries[graphic] = {**item, "variants": []}
        counts = {}
        for lod in SPEC["lod"]:
            source = geometry / f"{graphic}-{lod}.glb"
            d, original = read_glb(source, binary=True)
            bounds, triangles = audit_geometry(d, item)
            counts[lod] = triangles
            for condition in STATES:
                destination = output / f"{graphic}-{SPEC['assetVersion']}-threejs-{lod}-{condition}.glb"
                d = read_glb(source)
                images = write_textured(destination, d, original, item, lod, condition, cache)
                if images < 3:
                    raise ValueError(f"{graphic}: missing PBR maps")
                entry["variants"].append({"filename": destination.name, "lod": lod, "condition": condition,
                                          "boundsM": bounds, "triangles": triangles, "embeddedMaps": images,
                                          "texturePx": SPEC["lod"][lod]["texturePx"]})
        if counts["high"] <= counts["low"]:
            raise ValueError(f"{graphic}: no reduction in LOD triangle count: {counts}")
        if index % 20 == 0:
            print(f"Embedded and validated PBR: {index} / {len(items)}", flush=True)
    return entries, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="re-export the same IDs after they are registered")
    args = parser.parse_args()
    PACKAGE.mkdir(parents=True, exist_ok=True)
    with (OUT / ".catalog.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        items = schedule(not args.rebuild)
        bake()
        with TemporaryDirectory(prefix="tazuo-next-100-", dir=OUT) as temp:
            entries, output = make_variants(items, Path(temp))
            registry = read_registry(OUT)
            for entry in entries.values():
                for variant in entry["variants"]:
                    record = register(OUT, registry, entry["key"], output / variant["filename"], {
                        "assetVersion": SPEC["assetVersion"], "design": entry["role"],
                        "axis": entry["axis"], "lod": variant["lod"], "condition": variant["condition"],
                        "generator": HERE.relative_to(ROOT).as_posix(),
                    }, "threejs")
                    variant.update(path=record["path"], sha256=record["sha256"])
            json_out(PACKAGE / "manifest.json", {
                "schemaVersion": 1, "assetVersion": SPEC["assetVersion"], "items": entries,
                "families": dict(Counter(entry["family"] for entry in entries.values())),
            })
            json_out(OUT / "models.json", registry)
            queues = queue(OUT, registry)
            manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
            manifest["queues"] = queues
            counts = manifest["counts"]
            counts.update(verifying=len(registry["items"]), pending=sum(q["pending"] for q in queues.values()),
                          modelFiles=sum(map(len, registry["items"].values())))
            json_out(OUT / "manifest.json", manifest)
        print("Registered 100 item IDs and 400 Three.js GLBs")


if __name__ == "__main__":
    main()
