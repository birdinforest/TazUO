#!/usr/bin/env python3
"""Build a catalog of item Graphics in a local Memento MUL installation."""
import argparse
import fcntl
import json
from pathlib import Path
import re

from collections import Counter, defaultdict

from characters import classify_equipment, import_mobiles, mobile_rows, mobile_usage
from catalog_data import animations, art_aliases, art_records, graphic_key, map_usage, multis, tile_data
from glb import checksum, describe, read_glb
from memento_save import usage
from model_registry import QUEUE_CATALOGS, ROOT, catalog_path, import_equipment, import_house, json_out, queue, read_registry, register

OUT = ROOT / "art/item"
FLAGS = ROOT / "src/ClassicUO.Assets/TileDataLoader.cs"
LAYERS = ROOT / "src/ClassicUO.Client/Game/Data/Layers.cs"
RULE_FILES = [
    ROOT / "src/ClassicUO.Client/Data/WorldMaterials/materials.json",
    ROOT / "docs/hd-static-registry.json",
]
MATERIAL_HINTS = [
    (r"\b(glass|bottle|flask|vial|crystal glass)\b", "glass"),
    (r"\b(stone|sandstone|granite|marble|slate|rock|boulder)\b", "stone"),
    (r"\b(wood|wooden|oak|pine|timber|plank|log)\b", "wood"),
    (r"\b(iron|steel|copper|bronze|brass|silver|gold|verite|valorite)\b", "metal"),
    (r"\b(leather|hide|fur)\b", "leather"),
    (r"\b(cloth|linen|silk|wool|carpet|tapestry|robe)\b", "cloth"),
    (r"\b(clay|ceramic|pottery|terracotta)\b", "ceramic"),
    (r"\b(paper|parchment|scroll)\b", "paper"),
    (r"\b(bone|skull|ivory)\b", "bone"),
]


def json_lines(path, rows):
    temp = path.with_suffix(path.suffix + ".tmp")
    count = 0
    with temp.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
            count += 1
    temp.replace(path)
    return count


def material_rules():
    materials = {}
    for source in RULE_FILES:
        content = json.loads(source.read_text(encoding="utf-8-sig"))
        for row in content.get("entries", content.get("items", [])):
            if row.get("category", "static") not in {"static", "item"} or not row.get("material"):
                continue
            materials[row["graphic"]] = {"name": row["material"], "source": source.relative_to(ROOT).as_posix(),
                                         "confidence": "project-assigned"}
    return materials


def material_for(graphic, tile, materials):
    if graphic in materials:
        return materials[graphic]
    name = tile.get("name") or ""
    matches = [family for pattern, family in MATERIAL_HINTS if re.search(pattern, name, re.I)]
    if matches:
        return {"name": matches[0], "candidates": matches, "source": "tiledata name", "confidence": "inferred"}
    if "Foliage" in tile.get("flags", []):
        return {"name": "foliage", "source": "tiledata flag", "confidence": "inferred"}
    return None


def build(args):
    data, out = args.data, args.output
    out.mkdir(parents=True, exist_ok=True)
    flag_source = FLAGS.read_text(encoding="utf-8-sig").split("public enum TileFlag", 1)[1]
    layer_source = LAYERS.read_text(encoding="utf-8-sig").split("public enum TooltipLayers", 1)[0]
    tiles, flag_size = tile_data(data / "tiledata.mul", flag_source, layer_source)
    art, invalid_art = art_records(data)
    aliases = art_aliases(data)
    maps, map_audit = map_usage(data)
    animate = animations(data, art, tiles)
    multi_records, in_multis = multis(data, flag_size, tiles)
    server, overrides, coverage, region, live_multis, custom_tiles = (
        usage(args.save, (0, 6906, 224, 6923, 234), args.server_source) if args.save
        else ({}, {}, {}, [], {}, {})
    )
    registry = read_registry(out)
    equipment = import_equipment(out, registry)
    house_graphics = import_house(out, registry, region)
    mobile_names = import_mobiles(out, registry)
    save_mobiles = args.save.parent / "Mobiles" if args.save else None
    mobile_counts, mobile_audit = mobile_usage(save_mobiles)
    models = registry["items"]
    materials = material_rules()
    graphics = (art.keys() | invalid_art.keys() | tiles.keys() | maps.keys() | server.keys() |
                in_multis.keys() | aliases.keys() | custom_tiles.keys() | {g for counts in overrides.values() for g in counts} |
                {int(key.split(":")[1], 16) for key in models if key.startswith("item:")})
    graphic_totals = {"originalArt": 0, "originalOpaquePixels": 0, "mapStatic": 0, "serverItem": 0,
                      "both": 0, "withAnimation": 0, "unknownMaterial": 0}

    def items():
        for graphic in sorted(graphics):
            hex_id = graphic_key(graphic)
            key = f"item:{hex_id}"
            tile = tiles.get(graphic, {})
            map_counts, server_counts = maps.get(graphic), server.get(graphic)
            kind = "both" if map_counts and server_counts else "map-static" if map_counts else "server-item" if server_counts else "unobserved"
            graphic_totals["mapStatic"] += bool(map_counts)
            graphic_totals["serverItem"] += bool(server_counts)
            graphic_totals["both"] += kind == "both"
            animation = animate(graphic)
            if graphic in equipment and equipment[graphic].get("anim_frames_total", 0):
                animation.update(hasAnimation=True, projectExtract=equipment[graphic])
            graphic_totals["withAnimation"] += animation["hasAnimation"] is True
            image = art.get(graphic) or invalid_art.get(graphic)
            graphic_totals["originalArt"] += graphic in art
            graphic_totals["originalOpaquePixels"] += bool(image and image.get("bboxPx"))
            material = material_for(graphic, tile, materials)
            graphic_totals["unknownMaterial"] += material is None
            yield {
                "key": key, "graphic": hex_id, "id": graphic, "name": tile.get("name"),
                "originalArt": image, "tiledata": tile or None, "material": material,
                "usage": {"kind": kind, "mapStaticCounts": map_counts or {},
                          "serverSnapshot": dict(server_counts) if args.save and server_counts else None,
                          "multiComponentOf": sorted(in_multis.get(graphic, [])),
                          "customHouseComponentCount": custom_tiles.get(graphic, 0) if args.save else None,
                          **({"serverGraphicOverrides": {graphic_key(k): v for k, v in sorted(overrides[graphic].items())}}
                             if graphic in overrides else {})},
                "animation": animation, **({"artAlias": aliases[graphic]} if graphic in aliases else {}),
            }

    regular_items, equipped_items = [], []
    for item in items():
        evidence = classify_equipment(item, models.get(item["key"], []))
        if evidence:
            item.update(catalogKind="equipment", equipmentEvidence=evidence)
            equipped_items.append(item)
        else:
            regular_items.append(item)
    items_count = json_lines(out / "items.jsonl", regular_items)
    mobiles = list(mobile_rows(data, mobile_counts, registry, mobile_names))
    json_lines(out / "characters-equipment.jsonl", [*equipped_items, *mobiles])
    npc_classes = defaultdict(Counter)
    for mobile in mobiles:
        for type_name, count in mobile["usage"]["serverClasses"].items():
            if not type_name.endswith(".PlayerMobile"):
                npc_classes[type_name][mobile["graphic"]] += count
    npc_count = json_lines(out / "npc-types.jsonl", (
        {"serverClass": name, "instances": bodies.total(),
         "bodies": [{"key": "mobile:" + body, "instances": count} for body, count in sorted(bodies.items())]}
        for name, bodies in sorted(npc_classes.items())
    ))

    def multi_rows():
        for key in sorted(multi_records.keys() | live_multis.keys()):
            graphic = graphic_key(key)
            yield {"key": f"multi:{graphic}", "id": key, "graphic": graphic,
                   **multi_records.get(key, {}),
                   "usage": {"kind": "multi", "serverSnapshot": dict(live_multis[key]) if key in live_multis else None}}

    multis_count = json_lines(out / "multis.jsonl", multi_rows())
    json_out(out / "models.json", registry)
    queues = queue(out, registry)
    files = ["art.mul", "artidx.mul", "tiledata.mul", "animdata.mul", "art.def", "Bodyconv.def",
             "multi.idx", "multi.mul", "Gumpidx.mul", "Gumpart.mul", "mobtypes.txt"]
    files.extend(name for i in range(1, 6) for name in
                 (f"anim{i if i > 1 else ''}.idx", f"anim{i if i > 1 else ''}.mul"))
    files.extend(name for map_record in map_audit.values() for name in (map_record["indexFile"], map_record["file"]))
    manifest = {
        "schemaVersion": 2, "assetVersion": "uo-item-catalog-v2",
        "dataSet": data.name, "tileFlagBits": flag_size * 8,
        "sources": {name: {"bytes": (data / name).stat().st_size, "sha256": checksum(data / name)}
                    for name in files if (data / name).is_file()},
        "mapAudit": map_audit,
        "saveAudit": {"snapshot": "/".join(args.save.parts[-3:]), "records": dict(coverage),
                      "multiClassificationFromServerSource": args.server_source is not None,
                      "sources": {name: {"bytes": (args.save / name).stat().st_size, "sha256": checksum(args.save / name)}
                                  for name in ("Items.idx", "Items.bin", "Items.tdb")}} if args.save else None,
        "mobileSaveAudit": {"snapshot": "/".join(save_mobiles.parts[-3:]), "records": dict(mobile_audit),
                            "sources": {name: {"bytes": (save_mobiles / name).stat().st_size,
                                               "sha256": checksum(save_mobiles / name)}
                                        for name in ("Mobiles.idx", "Mobiles.bin", "Mobiles.tdb")}}
                           if mobile_audit else None,
        "counts": {"items": items_count, "multis": multis_count, "equipment": len(equipped_items),
                   "mobiles": len(mobiles), "npcClasses": npc_count, "invalidArt": len(invalid_art),
                   "verifying": len(models), "pending": sum(q["pending"] for q in queues.values()),
                   "modelFiles": sum(map(len, models.values())), **graphic_totals},
        "queues": queues,
        "houseModelGraphics": house_graphics,
        "catalogFiles": ["items.jsonl", "multis.jsonl", "characters-equipment.jsonl", "npc-types.jsonl",
                         *QUEUE_CATALOGS, "models.json", "unmapped-models.json"],
    }
    json_out(out / "manifest.json", manifest)
    print(json.dumps(manifest["counts"], ensure_ascii=False))
    if coverage:
        print("Memento save:", dict(coverage))


def register_one(args):
    out = args.output
    kind, graphic = args.key.split(":")
    key = kind + ":" + graphic.upper().removeprefix("0X")
    catalogs = {"item": ("items.jsonl", "characters-equipment.jsonl"),
                "multi": ("multis.jsonl",), "mobile": ("characters-equipment.jsonl",)}
    found = False
    for filename in catalogs.get(kind, ()):
        with catalog_path(out, filename).open(encoding="utf-8") as rows:
            if any(json.loads(line)["key"] == key for line in rows):
                found = True
                break
    if not found:
        raise ValueError(f"{key} does not exist in the current catalog")
    registry = read_registry(out)
    asset = register(out, registry, key, args.glb,
                     {"submittedFilename": args.glb.name, "graphic": key.split(":")[1]}, "submitted")
    json_out(out / "models.json", registry)
    queues = queue(out, registry)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    counts = manifest["counts"]
    counts.update(verifying=len(registry["items"]), pending=sum(q["pending"] for q in queues.values()),
                  modelFiles=sum(map(len, registry["items"].values())))
    manifest["queues"] = queues
    json_out(out / "manifest.json", manifest)
    print(f"{key} verifying {asset['path']}")


def validate(args):
    import csv
    out = args.output
    registry = read_registry(out)["items"]
    catalog = {}
    queue_totals = {}
    for queue_name, filenames in QUEUE_CATALOGS.items():
        expected = set()
        statuses = queue_totals[queue_name] = Counter({"pending": 0, "verifying": 0})
        for filename in filenames:
            with catalog_path(out, filename).open(encoding="utf-8") as stream:
                for row in map(json.loads, stream):
                    key = row["key"]
                    if key in catalog:
                        raise ValueError(f"Duplicate catalog key {key}")
                    catalog[key] = row
                    expected.add(key)
        with (out / queue_name).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                key = row["key"]
                models = registry.get(key, [])
                if key not in expected:
                    raise ValueError(f"Unexpected or duplicate queue key {key} in {queue_name}")
                expected.remove(key)
                if row["status"] != ("verifying" if models else "pending") or int(row["modelCount"]) != len(models):
                    raise ValueError(f"Status or model count mismatch for {key}")
                statuses[row["status"]] += 1
        if expected:
            raise ValueError(f"Catalog membership mismatch in {queue_name}")
    if not registry.keys() <= catalog.keys():
        raise ValueError("Registry contains unlisted keys")
    checked = Counter()
    for key, models in registry.items():
        for model in models:
            path = out / model["path"]
            if not path.is_file() or path.stat().st_size != model["bytes"] or checksum(path) != model["sha256"]:
                raise ValueError(f"Missing or changed model for {key}: {model['path']}")
            if describe(read_glb(path))["vertices"] != model["vertices"]:
                raise ValueError(f"Geometry metadata changed for {key}")
            checked[model["kind"]] += 1
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    counts = manifest["counts"]
    if manifest["queues"] != queue_totals:
        raise ValueError("Manifest queue totals differ from CSV")
    if (sum(counts[k] for k in ("items", "multis", "equipment", "mobiles")),
        counts["verifying"], counts["pending"], counts["modelFiles"]) != (
        len(catalog), len(registry), len(catalog) - len(registry), checked.total()
    ):
        raise ValueError("Manifest counts do not match catalog, queue and registry")
    for seal in (out / "assemblies").glob("*/checksums.json"):
        for filename, record in json.loads(seal.read_text(encoding="utf-8")).items():
            file = seal.parent / filename
            if not file.is_file() or file.stat().st_size != record["bytes"] or checksum(file) != record["sha256"]:
                raise ValueError(f"Missing or changed assembly file {file}")
    print(f"{len(catalog)} catalog records, {len(registry)} verifying; {checked.total()} model files OK ({dict(checked)})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    commands = parser.add_subparsers(dest="command", required=True)
    builder = commands.add_parser("build")
    builder.add_argument("--data", type=Path, required=True)
    builder.add_argument("--save", type=Path, help="optional Memento Saves/Items directory")
    builder.add_argument("--server-source", type=Path, help="Memento World/Source, for classifying saved multis")
    builder.set_defaults(run=build)
    importer = commands.add_parser("register")
    importer.add_argument("key", help="e.g. item:020A, multi:0001 or mobile:0190")
    importer.add_argument("glb", type=Path)
    importer.set_defaults(run=register_one)
    commands.add_parser("validate").set_defaults(run=validate)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / ".catalog.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        args.run(args)


if __name__ == "__main__":
    main()
