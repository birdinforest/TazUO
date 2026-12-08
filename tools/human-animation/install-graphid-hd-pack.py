"""Install 4x review frames into the client GraphID animation pack."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from PIL import Image


def link_or_copy(source: Path, destination: Path):
    source = Path(source)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        destination.unlink()
    if source.name == "manifest.json":
        # copytree may otherwise hard-link the live manifest. The staged
        # manifest is rewritten below and must have its own inode.
        shutil.copy2(source, destination)
        return
    try:
        os.link(source, destination)
    except OSError:
        shutil.copy2(source, destination)


def copy_frame(source: Path, destination: Path):
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Runtime PNGs must not share an inode with editable review artwork.
    shutil.copy2(source, destination)


def graphic_text(value: str) -> str:
    if not isinstance(value, str) or not value.lower().startswith("0x"):
        raise ValueError(f"Expected a hex GraphID, got {value!r}")
    number = int(value, 16)
    if not 0 <= number <= 0xFFFF:
        raise ValueError(f"GraphID outside ushort range: {value}")
    return f"0x{number:04X}"


def checked_frame(source: Path, size: list[int]):
    if not source.is_file() or source.suffix.lower() != ".png":
        raise ValueError(f"Missing PNG: {source}")
    with Image.open(source) as image:
        if image.mode != "RGBA" or list(image.size) != size:
            raise ValueError(f"Wrong RGBA size: {source}")
        image.verify()


def prepare_target(review: Path, graphic: str, world_enabled: bool):
    manifest_path = review / graphic / "manifest.json"
    raw = manifest_path.read_bytes()
    manifest = json.loads(raw)
    if graphic_text(manifest["graphic"]) != graphic:
        raise ValueError(f"Wrong GraphID in {manifest_path}")
    if manifest["frameCount"] != len(manifest["frames"]):
        raise ValueError(f"Frame count mismatch in {manifest_path}")
    runtime_graphic = graphic_text(manifest.get("runtimeGraphic", graphic))
    rows = []
    files = []
    seen = set()
    for frame in manifest["frames"]:
        key = frame["group"], frame["direction"], frame["frame"]
        if key in seen:
            raise ValueError(f"Duplicate frame {graphic} {key}")
        seen.add(key)
        group, direction, number = key
        basename = f"{graphic}-g{group:02d}-d{direction}-f{number:02d}.png"
        variant = frame.get("4x")
        if variant is None:
            continue
        expected_size = variant["size"]
        expected_center = variant["center"]
        if (len(expected_size) != 2 or len(expected_center) != 2 or
                any(type(value) is not int for value in expected_size + expected_center) or
                any(value <= 0 or value > 4094 for value in expected_size)):
            raise ValueError(f"Invalid 4x size or anchor: {graphic} {key}")
        path = Path(variant["file"])
        if (path.is_absolute() or ".." in path.parts or path.name != basename or
                path.parts[0] != "frames-4x"):
            raise ValueError(f"Non-GraphID 4x frame path: {path}")
        source = review / graphic / path
        checked_frame(source, expected_size)
        relative = Path(graphic) / path
        rows.append({"group": group, "direction": direction, "frame": number,
                     "4x": {"file": relative.as_posix(), "width": expected_size[0],
                            "height": expected_size[1], "centerX": expected_center[0],
                            "centerY": expected_center[1]}})
        files.append((source, relative))
    target = {"graphic": graphic, "runtimeGraphic": runtime_graphic,
              "assetVersion": manifest["assetVersion"],
              "preferredDensity": 4,
              "sourceManifestSha256": hashlib.sha256(raw).hexdigest(),
              "worldEnabled": world_enabled, "frameCount": len(rows), "frames": rows}
    return target, files


def install(review: Path, runtime: Path, graphics: list[str], world_enabled: bool):
    graphics = [graphic_text(value) for value in graphics]
    if len(set(graphics)) != len(graphics):
        raise ValueError("Duplicate GraphID arguments")
    prepared = {graphic: prepare_target(review, graphic, world_enabled)
                for graphic in graphics}
    current = {"schemaVersion": 1, "targets": []}
    if runtime.exists():
        current = json.loads((runtime / "manifest.json").read_text())
    untouched = []
    for target in current["targets"]:
        if graphic_text(target["graphic"]) in prepared:
            continue
        frames = [{key: frame[key] for key in ("group", "direction", "frame", "4x")}
                  for frame in target["frames"] if "4x" in frame]
        untouched.append({**target, "preferredDensity": 4, "frames": frames,
                          "frameCount": len(frames)})
    combined = untouched + [target for target, _ in prepared.values()]
    runtime_ids = [graphic_text(target["runtimeGraphic"]) for target in combined]
    if len(set(runtime_ids)) != len(runtime_ids):
        raise ValueError("Multiple GraphIDs map to the same runtimeGraphic")
    combined.sort(key=lambda target: int(target["graphic"], 16))
    runtime.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".graphid-install-", dir=runtime.parent) as temp:
        temporary = Path(temp)
        stage = temporary / "staged"
        if runtime.exists():
            shutil.copytree(runtime, stage, copy_function=link_or_copy)
        else:
            stage.mkdir()
        for graphic, (_, files) in prepared.items():
            shutil.rmtree(stage / graphic, ignore_errors=True)
            for source, relative in files:
                copy_frame(source, stage / relative)
        for legacy_frames in stage.glob("*/frames-2x"):
            shutil.rmtree(legacy_frames)
        manifest_file = stage / "manifest.json"
        if manifest_file.exists():
            manifest_file.unlink()
        manifest_file.write_text(
            json.dumps({"schemaVersion": 1, "targets": combined}, indent=2) + "\n")
        old = temporary / "previous"
        if runtime.exists():
            runtime.rename(old)
        try:
            stage.rename(runtime)
        except BaseException:
            if old.exists():
                old.rename(runtime)
            raise
    print(f"Installed {', '.join(graphics)}: {sum(len(target['frames']) for target, _ in prepared.values())} GraphID frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path, help="Review root with <GraphID>/manifest.json")
    parser.add_argument("runtime", type=Path, help="Client GraphID pack root")
    parser.add_argument("graphics", nargs="+", help="GraphID values such as 0x003D")
    parser.add_argument("--world", action="store_true", help="Enable these Graphics for non-player mobiles")
    args = parser.parse_args()
    install(args.review, args.runtime, args.graphics, args.world)
