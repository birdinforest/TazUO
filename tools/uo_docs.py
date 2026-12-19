"""Mirror the two approved manuals to the household SMB share and detect drift."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOLUME = Path("/Volumes/forrrest-pc-15")
DEST = VOLUME / "UO_ID_Workflow/docs"
MANUALS = {
    "00-START.txt": "docs/uo-production.md",
    "01-Technical.txt": "tools/uo-comfy-ids.md",
}


def payload():
    data = {name: (ROOT / source).read_bytes() for name, source in MANUALS.items()}
    sources = {ROOT / name for name in MANUALS.values()}
    for pattern in (
        "uo_*.py",
        "test_uo*.py",
        "uo-comfy-ids",
        "uo-run-windows.cmd",
        "art_storage.py",
        "hd_static_queue.py",
        "item-catalog/catalog_data.py",
    ):
        sources.update((ROOT / "tools").glob(pattern))
    hashes = {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(sources)
    }
    data["manifest.json"] = json.dumps(
        {"manuals": MANUALS, "sourceSHA256": hashes}, indent=2, sort_keys=True
    ).encode()
    return data


def sync(dest, publish=False):
    files = payload()
    if publish:
        dest.mkdir(exist_ok=True)
    for name, data in files.items():
        path = dest / name
        if path.is_file() and path.read_bytes() == data:
            continue
        if publish:
            with tempfile.TemporaryDirectory(dir=dest) as tmp:
                stage = Path(tmp) / name
                stage.write_bytes(data)
                stage.replace(path)
        if not path.is_file() or path.read_bytes() != data:
            raise ValueError(f"Documentation or source version mismatch: {path}")
    print("Verified", dest, *files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--publish", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not VOLUME.is_mount() or not (DEST.parent / "engine/uo_assembly.py").is_file():
        parser.error("Mount the household L share first")
    sync(DEST, args.publish)
