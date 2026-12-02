#!/usr/bin/env python3
"""Verify the source or packaged TazUO dragon directory."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

DEFAULT = (Path(__file__).resolve().parents[2]
           / "src/ClassicUO.Client/Data/WorldModels/mob.dragon.normal")
REQUIRED_CLIPS = {
    "Idle_Breathe_v7", "Walk_v3", "Takeoff_v4_inplace",
    "Hover_v10_inplace", "Fly_v5_inplace", "Land_v5_inplace",
    "Roar_v10", "Idle_LookAround_v7", "Idle_Stretch_v10", "Idle_WingShake_v7",
    "Attack_Fire_v6", "Attack_AirFire_v8_inplace",
}


def verify(folder: Path) -> None:
    manifest = json.loads((folder / "manifest.json").read_text())
    if manifest["schemaVersion"] != 1 or manifest["id"] != "mob.dragon.normal":
        raise ValueError("Unsupported world-model manifest")
    model = manifest["files"]["model"]
    path = folder / model["path"]
    if path.parent != folder or path.suffix != ".glb":
        raise ValueError("The GLB must be beside its manifest")
    data = path.read_bytes()
    if len(data) != model["bytes"] or hashlib.sha256(data).hexdigest() != model["sha256"]:
        raise ValueError("GLB size or SHA-256 does not match the manifest")
    magic, version, length, json_size, chunk = struct.unpack_from("<5I", data)
    if (magic, version, length, chunk) != (0x46546C67, 2, len(data), 0x4E4F534A):
        raise ValueError("Invalid GLB header or JSON chunk")
    gltf = json.loads(data[20:20 + json_size])
    if REQUIRED_CLIPS - {clip["name"] for clip in manifest["animations"]}:
        raise ValueError("Required animation missing from manifest")
    if REQUIRED_CLIPS - {clip["name"] for clip in gltf["animations"]}:
        raise ValueError("Required animation missing from GLB")
    rider = json.loads((folder / "rider.json").read_text())
    if rider["bone"] not in {node.get("name") for node in gltf["nodes"]}:
        raise ValueError("Rider bone missing from GLB")
    print(f"Verified {path.name}: {len(data):,} bytes, SHA-256, {len(REQUIRED_CLIPS)} clips, rider socket")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=DEFAULT)
    verify(parser.parse_args().folder.resolve())
