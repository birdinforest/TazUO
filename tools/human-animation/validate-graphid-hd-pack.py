"""Check a client GraphID animation pack and its optional build copy."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image


def validate(pack: Path, reference: Path | None = None):
    manifest = json.loads((pack / "manifest.json").read_text())
    assert manifest["schemaVersion"] == 1
    seen_graphics = set()
    seen_runtime_graphics = set()
    seen_keys = set()
    listed_files = set()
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
        for frame in target["frames"]:
            key = (runtime_graphic, frame["group"], frame["direction"], frame["frame"])
            assert key not in seen_keys, key
            seen_keys.add(key)
            for density in (2, 4):
                variant = frame if density == 2 else frame["4x"]
                relative = Path(variant["file"])
                expected_name = (f"{graphic}-g{frame['group']:02d}-d{frame['direction']}"
                                 f"-f{frame['frame']:02d}.png")
                assert not relative.is_absolute() and ".." not in relative.parts
                assert relative.parts[0] == graphic
                assert relative.parts[1] == f"frames-{density}x"
                assert relative.name == expected_name
                assert relative not in listed_files
                listed_files.add(relative)
                if density == 4:
                    for field in ("width", "height", "centerX", "centerY"):
                        assert variant[field] == frame[field] * 2
                path = pack / relative
                with Image.open(path) as image:
                    assert image.mode == "RGBA"
                    assert image.size == (variant["width"], variant["height"])
                    image.verify()
                if reference is not None:
                    other = reference / relative
                    assert other.is_file()
                    assert hashlib.sha256(path.read_bytes()).digest() == \
                           hashlib.sha256(other.read_bytes()).digest(), relative
        summary[graphic] = target["frameCount"]
    assert {path.relative_to(pack) for path in pack.rglob("*.png")} == listed_files
    print(f"Validated {len(seen_keys)} GraphID frames, {len(listed_files)} PNGs: {summary}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    validate(args.pack, args.reference)
