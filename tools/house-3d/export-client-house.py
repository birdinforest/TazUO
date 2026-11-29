#!/usr/bin/env python3
"""Bake the reviewed Three.js GLB into the native Skara renderer's mesh format.

The source GLB stays authoritative.  Run with the house texture virtualenv's
Python (numpy and Pillow); no runtime glTF parser or Three.js is required.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from collections import defaultdict
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "output/skara-wall-entrance-details.glb"
DEST = ROOT.parent.parent / "src/ClassicUO.Client/Data/SkaraHybridLab/House"
MODEL_ORIGIN = (6914, 229, 0)
LAB_ORIGIN = (6941, 257, 0)
TILE = 1.16
HEIGHT = 2.52 / 20 * 8
MAX_VERTICES = 30000


def glb(path):
    data = path.read_bytes()
    if data[:4] != b"glTF":
        raise ValueError("Not a binary glTF")
    json_size, kind = struct.unpack_from("<II", data, 12)
    if kind != 0x4E4F534A:
        raise ValueError("Missing glTF JSON chunk")
    document = json.loads(data[20:20 + json_size])
    binary_header = 20 + json_size
    binary_size, kind = struct.unpack_from("<II", data, binary_header)
    if kind != 0x004E4942:
        raise ValueError("Missing glTF binary chunk")
    binary = memoryview(data)[binary_header + 8:binary_header + 8 + binary_size]
    return data, document, binary


def accessor(document, binary, index):
    spec = document["accessors"][index]
    view = document["bufferViews"][spec["bufferView"]]
    dtype = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[spec["componentType"]]
    count = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[spec["type"]]
    item = np.dtype(dtype)
    stride = view.get("byteStride", item.itemsize * count)
    offset = view.get("byteOffset", 0) + spec.get("byteOffset", 0)
    return np.ndarray((spec["count"], count), dtype=item, buffer=binary,
                      offset=offset, strides=(stride, item.itemsize))


def matrix(node):
    if "matrix" in node:
        return np.asarray(node["matrix"], dtype=np.float64).reshape((4, 4)).T
    out = np.eye(4)
    if "rotation" in node:
        x, y, z, w = node["rotation"]
        out[:3, :3] = [[1 - 2 * (y*y + z*z), 2 * (x*y - z*w), 2 * (x*z + y*w)],
                        [2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w)],
                        [2 * (x*z - y*w), 2 * (y*z + x*w), 1 - 2 * (x*x + y*y)]]
    out[:3, :3] *= node.get("scale", [1, 1, 1])
    out[:3, 3] = node.get("translation", [0, 0, 0])
    return out


def image(document, binary, index):
    entry = document["images"][index]
    view = document["bufferViews"][entry["bufferView"]]
    start = view.get("byteOffset", 0)
    return Image.open(BytesIO(binary[start:start + view["byteLength"]])).convert("RGBA")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, default=MODEL)
    parser.add_argument("--dest", type=Path, default=DEST)
    args = parser.parse_args()
    source, document, binary = glb(args.model)
    args.dest.mkdir(parents=True, exist_ok=True)
    texdir = args.dest / "textures"
    texdir.mkdir(exist_ok=True)

    def texture(index):
        if index is None:
            return None
        return document["textures"][index]["source"]

    referenced = set()
    materials = []
    for item in document["materials"]:
        pbr = item.get("pbrMetallicRoughness", {})
        color = texture(pbr.get("baseColorTexture", {}).get("index"))
        normal = texture(item.get("normalTexture", {}).get("index"))
        orm = texture(pbr.get("metallicRoughnessTexture", {}).get("index"))
        referenced.update(x for x in (color, normal, orm) if x is not None)
        materials.append({"name": item.get("name", "material"), "color": color,
                          "normal": normal, "orm": orm,
                          "tint": pbr.get("baseColorFactor", [1, 1, 1, 1])[:3],
                          "roughness": pbr.get("roughnessFactor", 1),
                          "metallic": pbr.get("metallicFactor", 0)})
    for index in sorted(referenced):
        pic = image(document, binary, index)
        pic.thumbnail((512, 512), Image.Resampling.LANCZOS)
        pic.save(texdir / f"{index:03}.png", optimize=True)

    buckets = defaultdict(list)
    nodes = document["nodes"]
    root = nodes[document["scenes"][0]["nodes"][0]]
    for layer, child in enumerate(root["children"]):
        def visit(index, parent):
            node = nodes[index]
            world = parent @ matrix(node)
            if "mesh" in node:
                for primitive in document["meshes"][node["mesh"]]["primitives"]:
                    attributes = primitive["attributes"]
                    position = accessor(document, binary, attributes["POSITION"]).astype(np.float64)
                    normal = accessor(document, binary, attributes["NORMAL"]).astype(np.float64)
                    uv = accessor(document, binary, attributes["TEXCOORD_0"]).astype(np.float32)
                    if "indices" in primitive:
                        order = accessor(document, binary, primitive["indices"]).ravel()
                        position, normal, uv = position[order], normal[order], uv[order]
                    if len(position) % 3:
                        raise ValueError(f"Primitive at node {index} is not triangles")
                    local = position @ world[:3, :3].T + world[:3, 3]
                    local[:, 0] = local[:, 0] / TILE + MODEL_ORIGIN[0] - LAB_ORIGIN[0]
                    local[:, 1] = local[:, 1] / HEIGHT + (MODEL_ORIGIN[2] - LAB_ORIGIN[2]) / 8
                    local[:, 2] = local[:, 2] / TILE + MODEL_ORIGIN[1] - LAB_ORIGIN[1]
                    scaled = np.diag([1 / TILE, 1 / HEIGHT, 1 / TILE]) @ world[:3, :3]
                    normals = normal @ np.linalg.inv(scaled)
                    normals /= np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1e-8)
                    packed = np.column_stack((local, normals, uv)).astype("<f4")
                    buckets[(layer, primitive.get("material", 0))].append(packed)
            for nested in node.get("children", []):
                visit(nested, world)
        visit(child, np.eye(4))

    parts = []
    with (args.dest / "house-mesh.bin").open("wb") as stream:
        stream.write(b"SKHOUSE1")
        stream.write(struct.pack("<I", 0))
        for (layer, material), arrays in sorted(buckets.items()):
            vertices = np.concatenate(arrays)
            for start in range(0, len(vertices), MAX_VERTICES):
                chunk = vertices[start:start + MAX_VERTICES]
                stream.write(struct.pack("<BHI", layer, material, len(chunk)))
                stream.write(chunk.tobytes())
                parts.append((layer, material, len(chunk)))
        stream.seek(8)
        stream.write(struct.pack("<I", len(parts)))

    building = json.loads((ROOT / "assets/map-building/building.json").read_text())
    manifest = {"source": args.model.name, "sha256": hashlib.sha256(source).hexdigest(),
                "map": 0, "bounds": building["bounds"], "origin": list(MODEL_ORIGIN),
                "materials": materials, "vertices": sum(p[2] for p in parts),
                "parts": len(parts),
                "lights": [{"x": 6907 + x, "y": 225 + y, "z": level + 13.2}
                           for level, points in ((5, ((0, 0), (6, 4), (14, 7))),
                                                 (25, ((0, 0), (7, 7), (14, 7))))
                           for x, y in points]}
    (args.dest / "house.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{len(parts)} parts, {manifest['vertices']} vertices, {len(referenced)} textures")


if __name__ == "__main__":
    main()
