#!/usr/bin/env python3
"""Validate and register the five first-queue candidate model packages."""
import fcntl
import json
from pathlib import Path
from struct import unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from glb import checksum, describe, read_glb
from model_registry import ROOT, json_out, queue, read_registry, register

SPEC = json.loads((HERE / "spec.json").read_text())
OUT = ROOT / "art/item"
PACKAGE = OUT / SPEC["assetVersion"]


def require(test, detail):
    if not test:
        raise ValueError(detail)


def triangles(document):
    return sum(document["accessors"][part.get("indices", part["attributes"]["POSITION"])]["count"] // 3
               for mesh in document["meshes"] for part in mesh["primitives"])


def texture_data(document, payload, info):
    image = document["images"][document["textures"][info["index"]]["source"]]
    view = document["bufferViews"][image["bufferView"]]
    offset = view.get("byteOffset", 0)
    return payload[offset:offset + view["byteLength"]]


def review(path, lod, marker):
    document, payload = read_glb(path, binary=True)
    details = describe(document)
    capacity = SPEC["lod"][lod]["texturePx"]
    for material in document["materials"]:
        pbr = material["pbrMetallicRoughness"]
        if marker:
            require(material.get("alphaMode") in {"MASK", "BLEND"} and pbr["baseColorFactor"][3] == 0,
                    f"{path.name}: do not export a visible marker")
            continue
        maps = [pbr["baseColorTexture"], pbr["metallicRoughnessTexture"],
                material["normalTexture"], material["occlusionTexture"]]
        for info in maps:
            png = texture_data(document, payload, info)
            require(png.startswith(b"\x89PNG") and unpack_from(">II", png, 16) == (capacity, capacity),
                    f"{path.name}: invalid image or wrong texture tier")
    if not marker:
        low, high = details["boundsM"]["min"], details["boundsM"]["max"]
        require(-.004 <= low[1] <= .012 and 1.48 <= high[1] <= 1.53, f"{path.name}: unexpected floor or crown height")
    return {"triangles": triangles(document), "boundsM": details["boundsM"]}


def main():
    locked = (OUT / ".catalog.lock").open("a")
    with locked:
        fcntl.flock(locked, fcntl.LOCK_EX)
        catalog = {item["key"]: item for item in map(json.loads, (OUT / "items.jsonl").open(encoding="utf-8"))
                   if item["graphic"] in SPEC["items"]}
        registry = read_registry(OUT)
        entries = {}
        for graphic, item in SPEC["items"].items():
            key = f"item:{graphic}"
            require(key in catalog, f"Catalog missing {key}")
            marker = item["kind"] == "marker"
            source = PACKAGE / "exports/blender" / f"{graphic}.blend"
            require(source.is_file() and source.stat().st_size > 1024, f"Missing editable Blender file for {graphic}")
            entry = entries[graphic] = {
                "key": key, "kind": item["kind"], "editorOnly": marker,
                "originalArt": catalog[key]["originalArt"],
                "tileHeightZ": catalog[key]["tiledata"]["heightZ"],
                "blenderSource": {"path": source.relative_to(OUT).as_posix(), "sha256": checksum(source)},
                "variants": [],
            }
            for backend in ("threejs", "blender"):
                for condition in ("new", "aged"):
                    tiers = {}
                    for lod in ("high", "low"):
                        path = PACKAGE / "exports" / backend / f"{graphic}-{backend}-{lod}-{condition}.glb"
                        result = tiers[lod] = review(path, lod, marker)
                        if not marker:
                            bounds = result["boundsM"]
                            along = 2 if item["yawDegrees"] == 90 else 0
                            inner_edge = bounds["min"][along] if item["side"] == 1 or along == 2 else bounds["max"][along]
                            require(abs(inner_edge) <= .002, f"{path.name}: half changed its joining plane")
                        entry["variants"].append({
                            "path": path.relative_to(OUT).as_posix(), "sha256": checksum(path),
                            "backend": backend, "lod": lod, "condition": condition, **result,
                        })
                    if not marker:
                        require(tiers["high"]["triangles"] > tiers["low"]["triangles"],
                                f"{graphic} {backend}: LOD triangle counts did not decrease")
        for entry in entries.values():
            for variant in entry["variants"]:
                model = register(OUT, registry, entry["key"], OUT / variant["path"], {
                    "file": (OUT / variant["path"]).relative_to(ROOT).as_posix(),
                    "assetVersion": SPEC["assetVersion"], "lod": variant["lod"], "condition": variant["condition"],
                    "editorOnly": entry["editorOnly"], "blenderSource": entry["blenderSource"]["path"],
                }, variant["backend"])
                variant["registeredPath"] = model["path"]
        json_out(PACKAGE / "manifest.json", {"schemaVersion": 1, "assetVersion": SPEC["assetVersion"],
                                            "houseGrid": SPEC["houseGrid"], "items": entries})
        json_out(OUT / "models.json", registry)
        queues = queue(OUT, registry)
        manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
        manifest["queues"] = queues
        manifest["counts"].update(verifying=len(registry["items"]), pending=sum(q["pending"] for q in queues.values()),
                                  modelFiles=sum(map(len, registry["items"].values())))
        json_out(OUT / "manifest.json", manifest)
    print(f"{len(entries)} item IDs verified, {sum(len(e['variants']) for e in entries.values())} GLBs registered")


if __name__ == "__main__":
    main()
