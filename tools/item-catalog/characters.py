"""Classify item equipment and index character Body IDs separately from art Graphics."""
from collections import Counter, defaultdict
import json
from mmap import ACCESS_READ, mmap
import re
from struct import unpack_from

from catalog_data import graphic_key
from memento_save import INDEX, Record
from model_registry import ROOT, register

EQUIPMENT_FLAGS = {"Wearable", "Weapon", "Armor"}
WEAR_LAYERS = set(range(1, 21)) | {22, 23, 24, 25}
PROP_FLAGS = {"Wall", "Window", "Door", "Roof", "Background", "Surface"}


def classify_equipment(item, models):
    tile = item.get("tiledata") or {}
    flags = set(tile.get("flags", []))
    if flags & EQUIPMENT_FLAGS:
        return {"source": "tiledata flags", "flags": sorted(flags & EQUIPMENT_FLAGS)}
    if tile.get("layer") in WEAR_LAYERS and tile.get("equipmentAnimID") and not flags & PROP_FLAGS:
        return {"source": "tiledata equipment layer and animation", "layer": tile["layer"]}
    if any(model["source"].get("file", "").startswith(("art/Armor/", "art/weapon/")) for model in models):
        return {"source": "project equipment model"}
    return None


def mobile_body(reader):
    # Memento Mobile.Serialize v37, through the saved body. No names or serials are retained.
    reader.skip(89)  # feature options, race settings, hair/sound IDs and data integers
    for _ in range(5):
        reader.string()
    reader.skip(24)  # last stat gains
    hair = reader.read("B")
    if hair & ~3:
        raise ValueError("unknown hair flags")
    for _ in range(hair.bit_count()):
        if reader.read("i") != 0:
            raise ValueError("unknown hair version")
        reader.skip(8)
    reader.skip(17)  # race byte, tithing, corpse, creation time
    reader.skip(4 * reader.read("i"))  # stabled mobiles
    reader.skip(1)  # cant walk
    if reader.read("B") != 1:
        raise ValueError("unknown virtue version")
    reader.skip(4 * reader.read("B").bit_count())
    reader.skip(69)  # guild, combat, hunger and location fields
    body = reader.read("i")
    if not 0 <= body <= 0xFFFF:
        raise ValueError("invalid mobile Body")
    return body


def mobile_usage(root):
    counts, audit = defaultdict(Counter), Counter()
    if root is None or not (root / "Mobiles.idx").is_file():
        return counts, audit
    index = (root / "Mobiles.idx").read_bytes()
    if 4 + INDEX.size * unpack_from("<i", index)[0] != len(index):
        raise ValueError("Memento Mobiles.idx record count mismatch")
    data = (root / "Mobiles.tdb").read_bytes()
    types = Record(data, 0, len(data))
    names = [types.string(nullable=False, decode=True) for _ in range(types.read("i"))]
    with (root / "Mobiles.bin").open("rb") as stream, mmap(stream.fileno(), 0, access=ACCESS_READ) as data:
        for type_id, _, start, length in INDEX.iter_unpack(memoryview(index)[4:]):
            audit["indexed"] += 1
            if start < 0 or length < 4 or start + length > len(data) or not 0 <= type_id < len(names):
                audit["invalidIndex"] += 1
                continue
            reader = Record(data, start, start + length)
            version = reader.read("i")
            if version != 37:
                audit[f"unsupportedVersion:{version}"] += 1
                continue
            try:
                body = mobile_body(reader)
            except ValueError:
                audit["invalidRecord"] += 1
                continue
            counts[body][names[type_id]] += 1
            audit["decoded"] += 1
    return counts, audit


def import_mobiles(out, registry):
    names = {}
    for folder in sorted((ROOT / "art/character").glob("*_0x????")):
        meta = folder / "meta.json"
        if not meta.is_file():
            continue
        record = json.loads(meta.read_text(encoding="utf-8-sig"))
        body = int(record["body_id"]["decimal"])
        graphic = graphic_key(body)
        names[body] = record["name"]
        for file in sorted((folder / "models/threejs").glob("*.glb")):
            register(out, registry, f"mobile:{graphic}", file, {
                "file": file.relative_to(ROOT).as_posix(), "metadata": meta.relative_to(ROOT).as_posix(),
                "bodyID": graphic,
            }, "character")
    world_models = ROOT / "src/ClassicUO.Client/Data/WorldModels"
    for meta in sorted(world_models.glob("*/manifest.json")):
        record = json.loads(meta.read_text(encoding="utf-8-sig"))
        body = int(record["source"]["graphic"], 16)
        graphic = graphic_key(body)
        model = meta.parent / record["files"]["model"]["path"]
        if model.is_file():
            names[body] = record.get("name", meta.parent.name)
            register(out, registry, f"mobile:{graphic}", model, {
                "file": model.relative_to(ROOT).as_posix(), "metadata": meta.relative_to(ROOT).as_posix(),
                "bodyID": graphic,
            }, "world-model")
    return names


def mobile_rows(data, usage, registry, names):
    types = {}
    path = data / "mobtypes.txt"
    if path.is_file():
        for line_no, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
            raw, _, comment = line.partition("#")
            match = re.fullmatch(r"\s*(\d+)\s+(\w+)\s+([0-9a-fA-F]+)\s*", raw)
            if match:
                body, kind, flags = match.groups()
                types[int(body)] = (kind.lower(), "0x" + flags.upper(), comment.strip(), line_no)
    conversions = {}
    conv = data / "Bodyconv.def"
    if conv.is_file():
        for line in conv.read_text(errors="replace").splitlines():
            parts = line.partition("#")[0].split()
            if not parts or not all(re.fullmatch(r"-?\d+", word) for word in parts[:5]):
                continue
            body, *targets = map(int, parts[:5])
            conversions[body] = [{"id": graphic_key(target), "file": f"anim{i}.mul", "indexFile": f"anim{i}.idx"}
                                 for i, target in enumerate(targets, 2) if target >= 0]
    registered = {int(key.split(":")[1], 16) for key in registry["items"] if key.startswith("mobile:")}
    for body in sorted(types.keys() | usage.keys() | registered | names.keys()):
        graphic = graphic_key(body)
        kind, flags, comment, line = types.get(body, (None, None, None, None))
        classes = usage.get(body, Counter())
        players = sum(count for name, count in classes.items() if name.endswith(".PlayerMobile"))
        non_players = classes.total() - players
        known_models = registry["items"].get(f"mobile:{graphic}", [])
        yield {
            "key": f"mobile:{graphic}", "graphic": graphic, "bodyID": body, "catalogKind": "mobile",
            "name": names.get(body) or comment or None, "bodyType": kind,
            "clientDefinition": {"file": path.name, "line": line, "flagsHex": flags} if line else None,
            "usage": {"kind": "player-and-npc" if players and non_players else "player" if players
                      else "npc" if non_players else "unobserved",
                      "playerInstances": players, "npcInstances": non_players,
                      "serverClasses": dict(sorted(classes.items()))},
            "animation": {"hasAnimation": True if any(model["animationClips"] for model in known_models) else None,
                          "bodyConversions": conversions.get(body, [])},
        }
