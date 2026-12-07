"""Inspect local GLBs and extract the rigid nodes from the modular house pack."""
from copy import deepcopy
from hashlib import file_digest
import json
import math
import struct


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_glb(path, binary=False):
    with path.open("rb") as stream:
        magic, version, size, length, kind = struct.unpack("<4sIII4s", stream.read(20))
        if (magic, version, kind, size) != (b"glTF", 2, b"JSON", path.stat().st_size):
            raise ValueError(f"{path}: invalid GLB header")
        document = json.loads(stream.read(length))
        if binary:
            size, kind = struct.unpack("<I4s", stream.read(8))
            if kind != b"BIN\0" or size + stream.tell() != path.stat().st_size:
                raise ValueError(f"{path}: invalid GLB buffer")
            return document, stream.read(size)
        return document


def matrix(node):
    if "matrix" in node:
        return node["matrix"]
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    a, b, c = node.get("scale", [1, 1, 1])
    p, q, r = node.get("translation", [0, 0, 0])
    return [(1 - 2 * (y*y + z*z)) * a, 2 * (x*y + z*w) * a, 2 * (x*z - y*w) * a, 0,
            2 * (x*y - z*w) * b, (1 - 2 * (x*x + z*z)) * b, 2 * (y*z + x*w) * b, 0,
            2 * (x*z + y*w) * c, 2 * (y*z - x*w) * c, (1 - 2 * (x*x + y*y)) * c, 0,
            p, q, r, 1]


def multiply(a, b):
    return [sum(a[k * 4 + row] * b[col * 4 + k] for k in range(4))
            for col in range(4) for row in range(4)]


def describe(document):
    materials, vertices = set(), 0
    low, high = [math.inf] * 3, [-math.inf] * 3

    def visit(index, parent):
        nonlocal vertices
        node = document["nodes"][index]
        transform = multiply(parent, matrix(node))
        if "mesh" in node:
            for primitive in document["meshes"][node["mesh"]]["primitives"]:
                if "material" in primitive:
                    material = document["materials"][primitive["material"]]
                    if material.get("name"):
                        materials.add(material["name"])
                accessor = document["accessors"][primitive["attributes"]["POSITION"]]
                vertices += accessor["count"]
                if "min" not in accessor or "max" not in accessor:
                    continue
                for row in range(3):
                    reach = [sorted([transform[col * 4 + row] * accessor[key][col] for key in ("min", "max")])
                             for col in range(3)]
                    low[row] = min(low[row], transform[12 + row] + sum(value[0] for value in reach))
                    high[row] = max(high[row], transform[12 + row] + sum(value[1] for value in reach))
        for child in node.get("children", []):
            visit(child, transform)

    for root in document["scenes"][document.get("scene", 0)]["nodes"]:
        visit(root, matrix({}))
    if vertices < 3:
        raise ValueError("GLB scene has no drawable mesh")
    return {"boundsM": {"min": [round(v, 6) for v in low], "max": [round(v, 6) for v in high]}
            if all(math.isfinite(v) for v in low + high) else None,
            "pbrMaterials": sorted(materials), "vertices": vertices, "animationClips": [
              clip.get("name", f"clip-{i}") for i, clip in enumerate(document.get("animations", []))]}


def extract_nodes(document, payload, indices):
    result = {"asset": deepcopy(document["asset"])}
    if "extensionsUsed" in document:
        result["extensionsUsed"] = document["extensionsUsed"]
    if "extensionsRequired" in document:
        result["extensionsRequired"] = document["extensionsRequired"]
    remap, binary = {}, bytearray()

    def copy_ref(table, index):
        key = table, index
        if key in remap:
            return remap[key]
        records = result.setdefault(table, [])
        new_index = remap[key] = len(records)
        original = deepcopy(document[table][index])
        records.append(original)
        if table == "nodes":
            if "skin" in original:
                raise ValueError("only rigid nodes may be extracted")
            if "mesh" in original:
                original["mesh"] = copy_ref("meshes", original["mesh"])
            if "children" in original:
                original["children"] = [copy_ref("nodes", child) for child in original["children"]]
        elif table == "meshes":
            for primitive in original["primitives"]:
                if "indices" in primitive:
                    primitive["indices"] = copy_ref("accessors", primitive["indices"])
                if "material" in primitive:
                    primitive["material"] = copy_ref("materials", primitive["material"])
                for attributes in [primitive["attributes"], *primitive.get("targets", [])]:
                    for name, number in attributes.items():
                        attributes[name] = copy_ref("accessors", number)
        elif table == "materials":
            def textures(properties):
                for prop, value in properties.items():
                    if isinstance(value, dict):
                        if prop.endswith("Texture") and "index" in value:
                            value["index"] = copy_ref("textures", value["index"])
                        else:
                            textures(value)
            textures(original)
        elif table == "textures":
            for name, target in (("sampler", "samplers"), ("source", "images")):
                if name in original:
                    original[name] = copy_ref(target, original[name])
            for extension in original.get("extensions", {}).values():
                if "source" in extension:
                    extension["source"] = copy_ref("images", extension["source"])
        elif table in {"accessors", "images"}:
            if "bufferView" in original:
                original["bufferView"] = copy_ref("bufferViews", original["bufferView"])
            if "uri" in original or "sparse" in original:
                raise ValueError("house export requires embedded, non-sparse buffers")
        elif table == "bufferViews":
            if original["buffer"] != 0 or original.get("extensions"):
                raise ValueError("unexpected compressed or external buffer view")
            start = original.get("byteOffset", 0)
            end = start + original["byteLength"]
            if end > len(payload):
                raise ValueError("buffer view past the end of BIN data")
            binary.extend(b"\0" * (-len(binary) % 4))
            original["byteOffset"] = len(binary)
            binary.extend(payload[start:end])
        return new_index

    roots = [copy_ref("nodes", index) for index in indices]
    for index in roots:
        for field in ("matrix", "translation", "rotation", "scale"):
            result["nodes"][index].pop(field, None)
    result.update(scenes=[{"nodes": roots}], scene=0, buffers=[{"byteLength": len(binary)}])
    return result, binary


def write_glb(path, document, binary):
    payload = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode()
    payload += b" " * (-len(payload) % 4)
    padding = b"\0" * (-len(binary) % 4)
    with path.open("wb") as stream:
        stream.write(struct.pack("<4sIII4s", b"glTF", 2, len(payload) + len(binary) + len(padding) + 28, len(payload), b"JSON"))
        stream.write(payload)
        stream.write(struct.pack("<I4s", len(binary) + len(padding), b"BIN\0"))
        stream.write(binary)
        stream.write(padding)
