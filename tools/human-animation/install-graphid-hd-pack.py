"""Install versioned review frames into the client GraphID animation overlay."""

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
    preferred_density = manifest.get("preferredDensity", 2)
    if preferred_density not in (2, 4):
        raise ValueError(f"Unsupported preferred density: {preferred_density}")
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
        row = {"group": group, "direction": direction, "frame": number}
        for density in (2, 4):
            variant = frame[f"{density}x"]
            expected_size = variant["size"]
            expected_center = variant["center"]
            if (len(expected_size) != 2 or len(expected_center) != 2 or
                    any(not isinstance(value, int) for value in expected_size + expected_center) or
                    any(value <= 0 or value > 4094 for value in expected_size)):
                raise ValueError(f"Invalid size or anchor: {graphic} {key} at {density}x")
            if density == 2 and (expected_size != [frame["width"] * 2, frame["height"] * 2] or
                                 expected_center != [frame["centerX"] * 2, frame["centerY"] * 2]):
                raise ValueError(f"2x source geometry mismatch: {graphic} {key}")
            path = Path(variant["file"])
            if path.is_absolute() or ".." in path.parts or path.name != basename or \
                    path.parts[0] != f"frames-{density}x":
                raise ValueError(f"Non-GraphID frame path: {path}")
            source = review / graphic / path
            checked_frame(source, expected_size)
            relative = Path(graphic) / path
            metadata = {"file": relative.as_posix(), "width": expected_size[0],
                        "height": expected_size[1], "centerX": expected_center[0],
                        "centerY": expected_center[1]}
            if density == 2:
                row.update(metadata)
            else:
                row["4x"] = metadata
            files.append((source, relative))
        rows.append(row)
    target = {"graphic": graphic, "runtimeGraphic": runtime_graphic,
              "assetVersion": manifest["assetVersion"],
              "preferredDensity": preferred_density,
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
    untouched = [target for target in current["targets"]
                 if graphic_text(target["graphic"]) not in prepared]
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
