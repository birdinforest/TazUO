#!/usr/bin/env python3
"""Stage the FE Frostward client update from a published TazUO directory."""
import argparse
import hashlib
import json
import shutil
import struct
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory


ASSET_DIR = PurePosixPath("Data/Frostward")
TEXTURE = ASSET_DIR / "snowflake-burst.png"
MESH = ASSET_DIR / "frostward.mesh"
FILES = (TEXTURE, MESH, ASSET_DIR / "LICENSE", ASSET_DIR / "NOTICE.md", PurePosixPath("TazUO.dll"))
RETIRED_FILES = ("activation-v2.png", "activation-v2.json", "LICENSE", "NOTICE.md")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def stage(publish, output, exe_dir, version, base_manifest):
    if exe_dir.is_absolute() or ".." in exe_dir.parts or "\\" in str(exe_dir) or ":" in str(exe_dir):
        raise ValueError("--exe-dir must be relative to the Launcher client root")
    if exe_dir.parts and exe_dir.parts[0] == "Data Files":
        raise ValueError("The TazUO executable directory must be in the Launcher client root")
    if output.exists():
        raise FileExistsError(output)

    payloads = {file: (publish / file).read_bytes() for file in FILES}
    if not all(payloads.values()):
        raise ValueError("The client DLL, atlas, mesh, and licensing files must be nonempty")
    png = payloads[TEXTURE]
    if (len(png) < 24 or png[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
            or struct.unpack(">II", png[16:24]) != (1400, 1200)):
        raise ValueError("Expected the 1400 × 1200 legacy Frostward atlas")
    mesh = payloads[MESH]
    if len(mesh) < 8 or mesh[:4] != b"FRW1":
        raise ValueError("Expected a Frostward FRW1 mesh")

    entries = {}
    if base_manifest:
        base = json.loads(base_manifest.read_bytes())
        if base.get("hashAlgorithm", "sha256") != "sha256" or not isinstance(base.get("files"), list):
            raise ValueError("Expected a Launcher SHA-256 base manifest")
        entries = {entry["path"]: entry for entry in base["files"]}
        if len(entries) != len(base["files"]):
            raise ValueError("The base manifest contains duplicate paths")
        for name in RETIRED_FILES:
            retired = exe_dir / "Data/PixelFX/Frostward" / name
            entries.pop(retired.as_posix(), None)

    staged_entries = []
    for rel, data in payloads.items():
        path = (exe_dir / rel).as_posix()
        entry = {"path": path, "hash": digest(data), "size": len(data), "targetRoot": "client"}
        if path in entries and entries[path].get("targetRoot", "client") != "client":
            raise ValueError(f"Expected a client-root entry at {path}")
        entries[path] = entry
        staged_entries.append(entry)

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".frostward-", dir=output.parent) as temp:
        prepared = Path(temp) / "update"
        for rel, data in payloads.items():
            file = prepared / "clientRoot" / exe_dir / rel
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)

        def write_manifest(name, records):
            body = {"version": version, "hashAlgorithm": "sha256", "files": records}
            (prepared / name).write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")

        write_manifest("frostward-manifest-fragment.json", staged_entries)
        if base_manifest:
            write_manifest("manifest.json", [entries[key] for key in sorted(entries)])
        shutil.move(prepared, output)
    print(f"Staged {len(staged_entries)} client-root files in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("publish", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--exe-dir", type=PurePosixPath, default=PurePosixPath("TazUO"))
    parser.add_argument("--version", required=True)
    parser.add_argument("--base-manifest", type=Path)
    args = parser.parse_args()
    stage(args.publish, args.output, args.exe_dir, args.version, args.base_manifest)
