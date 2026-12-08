"""Check a client GraphID animation pack and its optional build copy."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

from PIL import Image


def read_pack(pack: Path, four_x_only: bool = False):
    manifest = json.loads((pack / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schemaVersion"] == 1
    seen_graphics = set()
    seen_runtime_graphics = set()
    seen_keys = set()
    listed_files = {}
    records = {}
    summary = {}
    for target in manifest["targets"]:
        graphic = target["graphic"]
        runtime_graphic = target["runtimeGraphic"]
        assert graphic.startswith("0x") and len(graphic) == 6
        assert runtime_graphic.startswith("0x") and len(runtime_graphic) == 6
        assert graphic not in seen_graphics
        seen_graphics.add(graphic)
        assert runtime_graphic not in seen_runtime_graphics
        seen_runtime_graphics.add(runtime_graphic)
        assert target["frameCount"] == len(target["frames"])
        assert target.get("preferredDensity", 2) in (2, 4)
        target_metadata = {key: value for key, value in target.items()
                           if key not in {"frames", "frameCount", "preferredDensity"}}
        for frame in target["frames"]:
            key = (runtime_graphic, frame["group"], frame["direction"], frame["frame"])
            assert key not in seen_keys, key
            seen_keys.add(key)
            variants = [(4, frame["4x"])] if "4x" in frame else []
            if not four_x_only and "file" in frame:
                variants.append((2, frame))
            for density, variant in variants:
                name = variant["file"]
                relative = PurePosixPath(name)
                assert not relative.is_absolute() and ".." not in relative.parts
                assert relative.as_posix() == name and relative.suffix.lower() == ".png"
                assert not any(char in name for char in '\\:\x00')
                if density == 4:
                    assert "frames-2x" not in (part.casefold() for part in relative.parts), relative
                size = variant["width"], variant["height"]
                assert all(type(value) is int and 0 < value <= 4094 for value in size)
                anchor = variant["centerX"], variant["centerY"]
                assert all(type(value) is int for value in anchor)
                path = pack / relative
                if relative not in listed_files:
                    assert path.resolve().is_relative_to(pack.resolve()), relative
                    with Image.open(path) as image:
                        assert image.mode == "RGBA" and image.size == size, relative
                        image.verify()
                    listed_files[relative] = size, hashlib.sha256(path.read_bytes()).digest()
                image_size, digest = listed_files[relative]
                assert size == image_size, relative
                records[(*key, density)] = (
                    target_metadata, size, anchor, digest,
                )
        summary[graphic] = target["frameCount"]
    assert {PurePosixPath(path.relative_to(pack).as_posix()) for path in pack.rglob("*")
            if path.is_file() and path.suffix.lower() == ".png"} == listed_files.keys()
    return records, len(listed_files), summary


def validate(pack: Path, reference: Path | None = None, allow_subset: bool = False,
             four_x_only: bool = False):
    records, pngs, summary = read_pack(pack, four_x_only)
    if reference is not None:
        expected, _, _ = read_pack(reference)
        if four_x_only:
            expected = {key: record for key, record in expected.items() if key[-1] == 4}
        if not allow_subset:
            assert records.keys() == expected.keys(), "GraphID frame coverage differs from reference"
        for key, record in records.items():
            assert record == expected.get(key), f"GraphID frame differs from reference: {key}"
    print(f"Validated {sum(summary.values())} GraphID frames, {pngs} PNGs: {summary}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--allow-subset", action="store_true",
                        help="Allow a subset of the reference's frame keys")
    parser.add_argument("--four-x-only", action="store_true",
                        help="Require that all PNGs are referenced as 4x frames")
    args = parser.parse_args()
    if args.allow_subset and args.reference is None:
        parser.error("--allow-subset requires --reference")
    validate(args.pack, args.reference, args.allow_subset, args.four_x_only)
