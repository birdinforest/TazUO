"""Register existing rigid item candidates using their documented Graphic IDs."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

from catalog_data import graphic_key
from glb import checksum, describe, extract_nodes, read_glb, write_glb

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "tools/house-3d/output/skara-fantasy-v1"


def json_out(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def read_registry(out):
    path = out / "models.json"
    if not path.is_file():
        return {"schemaVersion": 1, "items": {}}
    index = json.loads(path.read_text(encoding="utf-8"))
    if index["schemaVersion"] != 1:
        raise ValueError("unsupported model registry")
    return index


def register(out, registry, key, source, provenance, kind, filename=None):
    family, graphic = key.split(":")
    if family not in {"item", "multi", "mobile"} or not re.fullmatch("[0-9A-F]{4}", graphic):
        raise ValueError(f"invalid catalog key {key}")
    digest = checksum(source)
    models = registry["items"].setdefault(key, [])
    existing = next((model for model in models if model["sha256"] == digest), None)
    if existing:
        target = out / existing["path"]
        if not target.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        elif checksum(target) != digest:
            raise ValueError(f"{target}: existing model differs from its checksum")
        return existing
    document = read_glb(source)
    if any("uri" in image and not image["uri"].startswith("data:") for image in document.get("images", [])):
        raise ValueError(f"{source}: model requires external images")
    details = describe(document)
    folder = out / "models" / family / graphic
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (filename or source.name)
    if target.exists() and checksum(target) != digest:
        target = target.with_stem(f"{target.stem}-{digest[:10]}")
    if target.exists():
        if checksum(target) != digest:
            raise ValueError(f"{target}: checksum collision or modified file")
    else:
        shutil.copy2(source, target)
    model = {"path": target.relative_to(out).as_posix(), "sha256": digest, "bytes": target.stat().st_size,
             "kind": kind, "source": provenance, **details}
    models.append(model)
    return model


def import_equipment(out, registry):
    evidence = {}
    for category in ("weapon", "Armor"):
        for folder in sorted((ROOT / "art" / category).iterdir()):
            match = re.match(r"0x([0-9a-f]{4})(?:_|$)", folder.name, re.I)
            if not match or not folder.is_dir():
                continue
            graphic = match[1].upper()
            metadata_file = folder / "meta.json"
            if metadata_file.is_file():
                metadata = json.loads(metadata_file.read_text(encoding="utf-8-sig"))
                declared = metadata.get("item_id", {}).get("hex")
                if declared and int(declared, 16) != int(graphic, 16):
                    raise ValueError(f"Graphic mismatch in {metadata_file}")
            for file in sorted((folder / "models").glob("*/*.glb")):
                source = {"file": file.relative_to(ROOT).as_posix(), "graphic": graphic}
                if metadata_file.is_file():
                    source["metadata"] = metadata_file.relative_to(ROOT).as_posix()
                register(out, registry, f"item:{graphic}", file, source, file.parent.name)
            info = folder / "info.json"
            if info.is_file() and info.stat().st_size > 0:
                data = json.loads(info.read_text(encoding="utf-8-sig")).get("info", {})
                evidence[int(graphic, 16)] = {"source": info.relative_to(ROOT).as_posix(),
                                             **{k: data[k] for k in ("anim_groups", "anim_frames_total") if k in data}}
    return evidence


# Confirmed placements in Memento's Lodor decoration data and in the supplied save.
SKARA_FURNISHING_IDS = {
    "joinery-0375": ("06AD", "Planked oak door", [6922, 229, 5]),
    "object-1490": ("06A5", "Open doorway to the back library", [6910, 229, 5]),
    "object-1542": ("0BAD", "Wrought iron shop sign outside entrance", [6923, 225, 0]),
}


def import_house(out, registry, region):
    manifest = json.loads((BUNDLE / "manifest.json").read_text())
    seal = json.loads((BUNDLE / "checksums.json").read_text())
    bundle = out / "assemblies" / manifest["assetVersion"]
    bundle.mkdir(parents=True, exist_ok=True)
    for name, expected in seal.items():
        source = BUNDLE / name
        if checksum(source) != expected["sha256"]:
            raise ValueError(f"{source}: house package checksum mismatch")
        target = bundle / name
        if not target.is_file():
            shutil.copy2(source, target)
        elif checksum(target) != expected["sha256"]:
            raise ValueError(f"{target}: existing package checksum differs")
    shutil.copy2(BUNDLE / "checksums.json", bundle / "checksums.json")
    observed = {(graphic_key(g), x, y, z) for g, x, y, z, *_ in region}
    by_source = defaultdict(list)
    unmapped = []
    for part in manifest["parts"]:
        if part.get("map"):
            source = part["map"]
            by_source[part["placed"], source["graphic"]].append(part)
        elif part["id"] in SKARA_FURNISHING_IDS:
            graphic, label, xy = SKARA_FURNISHING_IDS[part["id"]]
            if part["label"] != label:
                raise ValueError(f"Skara part ID no longer points to {label}")
            registered = registry["items"].get(f"item:{graphic}", [])
            previously_confirmed = any(model["source"].get("node") == part["id"] and
                                       model["source"].get("sourcePosition") == xy for model in registered)
            if (graphic, *xy) in observed or previously_confirmed:
                by_source[True, graphic].append({**part, "mappedBy": "serverSavePlacement", "sourcePosition": xy})
            else:
                unmapped.append(part)
        elif part["role"] == "object":
            unmapped.append(part)
    for placed, glb_name in [(True, manifest["model"]), (False, manifest["alternateModel"])]:
        source_file = BUNDLE / glb_name
        document, binary = read_glb(source_file, binary=True)
        nodes = {node["name"]: i for i, node in enumerate(document["nodes"]) if "id" in node.get("extras", {})}
        with TemporaryDirectory(dir=out) as staging:
            for (is_placed, graphic), parts in sorted(by_source.items()):
                if is_placed != placed:
                    continue
                # Export a reusable representative for each source Hue. The full package preserves every placement.
                per_hue = {}
                for part in parts:
                    per_hue.setdefault(part.get("map", {}).get("hue", 0), part)
                for hue, part in sorted(per_hue.items()):
                    subset, data = extract_nodes(document, binary, [nodes[part["id"]]])
                    version = manifest["assetVersion"] + ("" if placed else "-alternate")
                    filename = version + (f"-hue-{hue}" if hue else "") + ".glb"
                    sample = Path(staging) / filename
                    write_glb(sample, subset, data)
                    source = {"assembly": (bundle / glb_name).relative_to(out).as_posix(), "node": part["id"],
                              "graphic": graphic, "hue": hue, "instances": len(parts),
                              "binding": part.get("mappedBy", "mapStatic")}
                    if "sourcePosition" in part:
                        source["sourcePosition"] = part["sourcePosition"]
                    register(out, registry, f"item:{graphic}", sample, source, "house-component")
    json_out(out / "unmapped-models.json", {"schemaVersion": 1, "assembly": (bundle / manifest["model"]).relative_to(out).as_posix(),
                                             "parts": unmapped})
    return sorted({key[1] for key in by_source})


QUEUE_CATALOGS = {
    "pending.csv": ("items.jsonl", "multis.jsonl"),
    "characters-equipment.csv": ("characters-equipment.jsonl",),
}

HD_QUEUE_FIELDS = ("hdPath", "hdWidth", "hdHeight", "hdScale", "hdStatus", "hdMetaPath", "hdSha256")
HD_ASSEMBLY_NOTES = "hdAssemblyNotes"
HD_PRESERVED_FIELDS = (*HD_QUEUE_FIELDS, HD_ASSEMBLY_NOTES)


def catalog_path(out, filename):
    path = out / filename
    if filename == "items.jsonl" and not path.exists() and (out / "items.json").is_file():
        return out / "items.json"
    return path


def hd_queue_metadata(path):
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if not set(HD_PRESERVED_FIELDS).intersection(rows.fieldnames or []):
            return {}
        return {row["key"]: [row.get(field, "") for field in HD_PRESERVED_FIELDS]
                for row in rows if any(row.get(field) for field in HD_PRESERVED_FIELDS)}


def queue(out, registry):
    totals = {}
    for queue_name, catalogs in QUEUE_CATALOGS.items():
        destination = out / queue_name
        hd = hd_queue_metadata(destination) if queue_name == "pending.csv" else {}
        temp = destination.with_suffix(".csv.tmp")
        counts = totals[queue_name] = {"pending": 0, "verifying": 0}
        with temp.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["key", "graphic", "name", "status", "usage", "hasAnimation",
                             "material", "modelCount", "modelPath", "catalogKind", *(HD_PRESERVED_FIELDS if hd else ())])
            for filename in catalogs:
                with catalog_path(out, filename).open(encoding="utf-8") as catalog:
                    for line in catalog:
                        item = json.loads(line)
                        models = registry["items"].get(item["key"], [])
                        animation = item.get("animation", {}).get("hasAnimation")
                        status = "verifying" if models else "pending"
                        counts[status] += 1
                        writer.writerow([item["key"], "0x" + item["graphic"], item.get("name") or "", status,
                                         item.get("usage", {}).get("kind", "multi"),
                                         "" if animation is None else str(animation).lower(),
                                         (item.get("material") or {}).get("name", ""), len(models),
                                         models[-1]["path"] if models else "",
                                         item.get("catalogKind", item["key"].split(":")[0]),
                                         *(hd.get(item["key"], [""] * len(HD_PRESERVED_FIELDS)) if hd else ())])
        temp.replace(destination)
    return totals
