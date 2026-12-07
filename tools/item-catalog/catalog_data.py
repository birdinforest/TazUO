"""Read the local MUL item, animation, map-static and multi indices."""
from collections import Counter, defaultdict
from mmap import ACCESS_READ, mmap
import re
from struct import Struct, unpack_from

INDEX = Struct("<iii")
STATIC = Struct("<HBBbH")



def graphic_key(value):
    return f"{value:04X}"


def tile_data(path, flag_enum, layer_enum):
    data = path.read_bytes()
    layouts = [(size, 512 * (4 + (size + 22) * 32), 4 + (size + 33) * 32) for size in (8, 4)]
    layouts = [(size, start, stride) for size, start, stride in layouts
               if start < len(data) and (len(data) - start) % stride == 0]
    if len(layouts) != 1:
        raise ValueError("ambiguous or invalid tiledata.mul layout")
    size, start, stride = layouts[0]
    flag_names = [(int(value, 16), name) for name, value in
                  re.findall(r"^\s*(\w+)\s*=\s*(0x[0-9A-Fa-f]+),?", flag_enum, re.M)]
    layers = {int(value, 16): name for name, value in re.findall(r"^\s*(\w+)\s*=\s*(0x[0-9A-Fa-f]+)", layer_enum, re.M)}
    flags_format = "<Q" if size == 8 else "<I"
    records = {}
    for graphic in range((len(data) - start) // stride * 32):
        offset = start + stride * (graphic // 32) + 4 + (size + 33) * (graphic % 32)
        flags = unpack_from(flags_format, data, offset)[0]
        weight, layer, count, anim, hue, light, height, raw = unpack_from("<BBIHHHB20s", data, offset + size)
        name = raw.split(b"\0", 1)[0].decode("utf-8", errors="replace").strip()
        if any((name, flags, weight, layer, count, anim, hue, light, height)):
            records[graphic] = {
                "name": name or None, "file": path.name, "offset": offset,
                "flagsHex": f"0x{flags:X}", "flags": [name for mask, name in flag_names if mask and flags & mask],
                "weight": weight, "layer": layer, "layerName": layers.get(layer), "countRaw": count,
                "equipmentAnimID": anim, "defaultHue": hue, "lightIndex": light, "heightZ": height,
            }
    return records, size


def alpha_box(payload):
    if len(payload) < 8:
        raise ValueError("short sprite")
    width, height = unpack_from("<hh", payload, 4)
    if not 0 < width <= 4096 or not 0 < height <= 4096 or 8 + height * 2 > len(payload):
        raise ValueError("invalid sprite dimensions")
    left, right, top, bottom = width, 0, height, 0
    base = 8 + height * 2
    for y in range(height):
        pos = base + 2 * unpack_from("<H", payload, 8 + 2 * y)[0]
        x = 0
        while pos + 4 <= len(payload):
            move, count = unpack_from("<HH", payload, pos)
            if not (move or count):
                break
            pos += 4
            x += move
            end = pos + count * 2
            if end > len(payload) or x + count > width or move + count >= 2048:
                raise ValueError("invalid sprite RLE run")
            first, last = pos, end
            while first < last and payload[first:first + 2] == b"\0\0":
                first += 2
            while last > first and payload[last - 2:last] == b"\0\0":
                last -= 2
            if last > first:
                left = min(left, x + (first - pos) // 2)
                right = max(right, x + (last - pos) // 2)
                top, bottom = min(top, y), max(bottom, y + 1)
            x += count
            pos = end
        else:
            raise ValueError("unterminated sprite RLE row")
    return [width, height], [left, top, right, bottom] if right > left and bottom > top else None


def art_records(root):
    result, invalid = {}, {}
    index = (root / "artidx.mul").read_bytes()
    with (root / "art.mul").open("rb") as stream, mmap(stream.fileno(), 0, access=ACCESS_READ) as art:
        for graphic, (offset, length, _) in enumerate(INDEX.iter_unpack(memoryview(index)[0x4000 * 12:])):
            if offset < 0 or length <= 0:
                continue
            source = dict(file="art.mul", indexFile="artidx.mul", index=graphic + 0x4000,
                          indexOffset=(graphic + 0x4000) * 12, offset=offset, length=length)
            try:
                if offset + length > len(art):
                    raise ValueError("entry beyond art.mul")
                size, bounds = alpha_box(art[offset:offset + length])
            except ValueError as error:
                if length >= 8 and offset + 8 <= len(art):
                    width, height = unpack_from("<hh", art, offset + 4)
                    if 0 < width <= 4096 and 0 < height <= 4096:
                        source.update(sizePx=[width, height], bboxPx=None, worldAnchorPx=[width // 2, height - 22])
                invalid[graphic] = {**source, "decodeError": str(error)}
                continue
            source.update(sizePx=size, bboxPx=bounds, worldAnchorPx=[size[0] // 2, size[1] - 22])
            result[graphic] = source
    return result, invalid


def art_aliases(root):
    path = root / "art.def"
    result = {}
    if path.is_file():
        for line in path.read_text(errors="replace").splitlines():
            match = re.match(r"\s*(\d+)\s*\{([^}]+)\}\s*(-?\d+)", line)
            if not match:
                continue
            index, candidates, hue = match.groups()
            index = int(index)
            if index >= 0x4000:
                result[index - 0x4000] = {
                    "file": path.name, "candidatesArtIndices": [int(x) for x in re.findall(r"-?\d+", candidates)],
                    "defaultHue": int(hue),
                }
    return result


def map_usage(root):
    all_maps, audit = defaultdict(dict), {}
    for index_path in sorted(root.glob("staidx[0-9].mul")):
        facet = int(index_path.stem[-1])
        data_path = root / f"statics{facet}.mul"
        counts, bad = Counter(), 0
        with data_path.open("rb") as stream, mmap(stream.fileno(), 0, access=ACCESS_READ) as data:
            for offset, size, _ in INDEX.iter_unpack(index_path.read_bytes()):
                if offset < 0 or size <= 0:
                    continue
                if offset + size > len(data) or size % STATIC.size:
                    bad += 1
                    continue
                batch = memoryview(data)[offset:offset + size]
                counts.update(row[0] for row in STATIC.iter_unpack(batch))
                batch.release()
        for graphic, count in counts.items():
            all_maps[graphic][str(facet)] = count
        audit[str(facet)] = {
            "indexFile": index_path.name, "file": data_path.name,
            "items": counts.total(), "graphics": len(counts), "unreadableBlocks": bad,
        }
    return all_maps, audit


def animations(root, art, tile):
    anim_file = root / "animdata.mul"
    sprite_data = anim_file.read_bytes() if anim_file.is_file() else None
    equipment = {}
    for file_number in (1, 2, 3, 4, 5):
        name = "anim" + (str(file_number) if file_number > 1 else "")
        idx, payload = root / f"{name}.idx", root / f"{name}.mul"
        if idx.is_file() and payload.is_file():
            equipment[file_number] = (idx.name, payload.name, idx.read_bytes(), payload.stat().st_size)
    bodyconv = {}
    bodyconv_file = root / "Bodyconv.def"
    if bodyconv_file.is_file():
        for row in bodyconv_file.read_text(errors="replace").splitlines():
            columns = row.split("#", 1)[0].split()
            try:
                values = [int(field, 0) for field in columns[:5]]
            except ValueError:
                continue
            if values:
                bodyconv[values[0]] = values[1:]
    gump_path, gump_data = root / "Gumpidx.mul", root / "Gumpart.mul"
    if not gump_path.is_file():
        gump_path, gump_data = root / "gumpidx.mul", root / "gumpart.mul"
    gumps = gump_path.read_bytes() if gump_path.is_file() and gump_data.is_file() else b""
    equipment_cache = {}

    def check_equipment(body):
        if body in equipment_cache:
            return equipment_cache[body]
        result = {"id": body, "directLegacy": [], "bodyConversions": []}
        for number, mapped in enumerate(bodyconv.get(body, []), 2):
            if mapped >= 0:
                result["bodyConversions"].append({"source": "Bodyconv.def", "fileNumber": number, "animationID": mapped})
        if body >= 400 and 1 in equipment:
            idx, filename, data, length = equipment[1]
            start = ((body - 400) * 175 + 35000) * 12
            end = start + 175 * 12
            if end <= len(data):
                present = sum(offset >= 0 and size > 0 and offset + size <= length
                              for offset, size, _ in INDEX.iter_unpack(data[start:end]))
                if present:
                    result["directLegacy"].append({"file": filename, "indexFile": idx,
                                                  "indexOffset": start, "populatedDirectionSlots": present})
        paperdoll = []
        for role, index in [("male", body + 50000), ("female", body + 60000)]:
            position = index * INDEX.size
            if position + INDEX.size <= len(gumps):
                offset, length, dimensions = INDEX.unpack_from(gumps, position)
                if offset >= 0 and length > 0 and offset + length <= gump_data.stat().st_size:
                    paperdoll.append({"role": role, "id": index, "file": gump_data.name, "indexFile": gump_path.name,
                                      "offset": offset, "length": length,
                                      "sizePx": [dimensions >> 16 & 0xffff, dimensions & 0xffff]})
        if paperdoll:
            result["paperdoll"] = paperdoll
        equipment_cache[body] = result
        return result

    def for_graphic(graphic):
        metadata = tile.get(graphic, {})
        flagged = "Animation" in metadata.get("flags", [])
        offset = graphic * 68 + 4 * (graphic // 8 + 1)
        world = None
        if sprite_data is not None and offset + 68 <= len(sprite_data):
            count = sprite_data[offset + 65]
            if count or flagged:
                frames = [graphic + value for value in unpack_from(f"<{min(count, 64)}b", sprite_data, offset)]
                world = {"file": anim_file.name, "offset": offset, "flagged": flagged, "frameCount": count,
                         "frameGraphics": [graphic_key(value) for value in frames],
                         "missingFrameGraphics": [graphic_key(value) for value in frames if value not in art],
                         "intervalRaw": sprite_data[offset + 66], "startRaw": sprite_data[offset + 67],
                         "enabled": flagged and 0 < count <= 64}
        equip = check_equipment(metadata["equipmentAnimID"]) if metadata.get("equipmentAnimID") else None
        has_animation = bool(world and world["enabled"] or equip and equip["directLegacy"])
        result = {"hasAnimation": has_animation if has_animation or not (equip or flagged) else None}
        if world:
            result["worldSprite"] = world
        if equip:
            result["equipment"] = equip
        return result
    return for_graphic


def multis(root, flag_size, tile):
    index_path, data_path = root / "multi.idx", root / "multi.mul"
    if not index_path.is_file() or not data_path.is_file():
        return {}, defaultdict(set)
    stride = 16 if flag_size == 8 else 12
    data = data_path.read_bytes()
    result, references = {}, defaultdict(set)
    for multi_id, (offset, length, _) in enumerate(INDEX.iter_unpack(index_path.read_bytes())):
        if offset < 0 or length <= 0:
            continue
        if offset + length > len(data) or length % stride:
            raise ValueError(f"invalid multi entry {graphic_key(multi_id)}")
        parts = [unpack_from("<HhhhI", data, pos) for pos in range(offset, offset + length, stride)]
        visible = [part for part in parts if part[4]]
        for graphic, *_ in visible:
            references[graphic].add(graphic_key(multi_id))
        bounds = ([[min(part[axis] for part in visible) for axis in (1, 2, 3)],
                   [max(part[axis] + (1 if axis < 3 else tile.get(part[0], {}).get("heightZ", 0))
                        for part in visible) for axis in (1, 2, 3)]] if visible else None)
        result[multi_id] = {"graphic": graphic_key(multi_id), "legacyWorldGraphic": graphic_key(multi_id + 0x4000),
                            "source": {"file": data_path.name, "indexFile": index_path.name, "offset": offset,
                                       "indexOffset": multi_id * INDEX.size, "length": length},
                            "boundsTilesAndZ": bounds, "componentCount": len(parts),
                            "visibleComponents": [[graphic_key(g), x, y, z, flags] for g, x, y, z, flags in visible]}
    return result, references
