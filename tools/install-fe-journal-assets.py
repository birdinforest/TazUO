#!/usr/bin/env python3
"""Install the local FE journal art pack after checking its manifest hashes."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "src/ClassicUO.Client/Data/QuestJournal"
MANIFEST = RUNTIME / "manifest.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "art/fe-quest-journal")
    parser.add_argument("--destination", type=Path, default=RUNTIME)
    args = parser.parse_args()

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    source = args.source.resolve()
    destination = args.destination.resolve()
    for filename, expected in manifest["files"].items():
        file = source / filename
        if not file.is_file():
            raise SystemExit(f"Missing FE journal art: {file}")
        actual = hashlib.sha256(file.read_bytes()).hexdigest()
        if actual != expected:
            raise SystemExit(f"FE journal art hash mismatch: {file}")
    destination.mkdir(parents=True, exist_ok=True)
    for filename in manifest["files"]:
        if (source / filename) != (destination / filename):
            shutil.copy2(source / filename, destination / filename)
    print(f"Installed {len(manifest['files'])} verified FE journal illustrations into {destination}")


if __name__ == "__main__":
    main()
