#!/usr/bin/env python3
"""Check that the saved Three.js GLBs preserve the completed 0005 HD art inputs."""
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from glb import checksum, describe, read_glb

OUT = HERE.parents[2] / "art/item/0005-hd-first-v1"


def image_for(document, binary, info):
    texture = document["textures"][info["index"]]
    image = document["images"][texture["source"]]
    view = document["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    return Image.open(io.BytesIO(binary[start:start + view["byteLength"]]))


def main():
    manifest = json.loads((OUT / "profile.json").read_text())
    sprite = np.array(Image.open(OUT / "hd/0005-albedo.png"))
    covered = sprite[..., 3] > 0
    if sprite.shape != (356, 176, 4) or np.any(sprite[~covered, :3]):
        raise ValueError("Invalid HD canvas or RGB outside its coverage")
    records = {}
    for lod in ["high", "low"]:
        path = OUT / f"0005-hd-first-{lod}.glb"
        doc, binary = read_glb(path, binary=True)
        metadata = doc["nodes"][doc["scenes"][0]["nodes"][0]]["extras"]
        if metadata["sourceGeneration"] != checksum(OUT / "generation.json"):
            raise ValueError("GLB does not refer to the completed HD candidate")
        if metadata["hdInputHashes"] != manifest["hdInputHashes"]:
            raise ValueError("GLB material provenance differs")
        material = doc["materials"][0]
        pbr = material["pbrMetallicRoughness"]
        # GLTFExporter flips the Three.js texture's top-left raster convention before embedding it.
        color = np.array(image_for(doc, binary, pbr["baseColorTexture"]).convert("RGB"))[::-1]
        if not np.array_equal(color[covered], sprite[..., :3][covered]):
            raise ValueError("GLB base color does not match covered HD pixels")
        for texture in (material["normalTexture"], material["occlusionTexture"], pbr["metallicRoughnessTexture"]):
            if image_for(doc, binary, texture).size != (176, 356):
                raise ValueError("GLB PBR channel is not in the authored atlas coordinates")
        count = sum(doc["accessors"][p.get("indices", p["attributes"]["POSITION"])]["count"] // 3
                    for mesh in doc["meshes"] for p in mesh["primitives"])
        records[lod] = {"file": path.name, "triangles": count,
                        "boundsM": describe(doc)["boundsM"], "sha256": checksum(path)}
    if records["high"]["triangles"] <= records["low"]["triangles"]:
        raise ValueError("Model profile did not reduce triangle count")
    report = {"exactCoveredBaseColorPixels": int(covered.sum()), "threejsModels": records,
              "browser": json.loads((OUT / "browser-check.json").read_text()),
              "acceptance": {"offline": "pass", "dropInSpriteReplacement": False, "runtimeInstalled": False}}
    (OUT / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
