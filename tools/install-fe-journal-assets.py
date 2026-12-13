#!/usr/bin/env python3
"""Install verified FE quest journal illustrations or the Expedition font."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "src/ClassicUO.Client/Data/QuestJournal"
MANIFEST = RUNTIME / "manifest.json"
FONT = ROOT / "src/ClassicUO.Assets/Data/QuestJournal/NotoSansCJKsc-Regular.otf"
FONT_URL = (
    "https://raw.githubusercontent.com/notofonts/noto-cjk/"
    "523d033d6cb47f4a80c58a35753646f5c3608a78/Sans/OTF/SimplifiedChinese/"
    "NotoSansCJKsc-Regular.otf"
)
FONT_SHA256 = "2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b"


def install_font() -> None:
    if FONT.is_file() and hashlib.sha256(FONT.read_bytes()).hexdigest() == FONT_SHA256:
        print(f"Expedition Quest Log font is verified: {FONT}")
        return

    FONT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=FONT.parent) as staging:
        downloaded = Path(staging) / FONT.name
        try:
            with urlopen(FONT_URL, timeout=30) as response, downloaded.open("wb") as output:
                shutil.copyfileobj(response, output)
        except OSError as error:
            raise SystemExit(f"Could not download the Expedition Quest Log font: {error}") from error
        if hashlib.sha256(downloaded.read_bytes()).hexdigest() != FONT_SHA256:
            raise SystemExit("Expedition Quest Log font SHA-256 mismatch.")
        downloaded.replace(FONT)
    print(f"Installed the verified Expedition Quest Log font into {FONT}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "art/fe-quest-journal")
    parser.add_argument("--destination", type=Path, default=RUNTIME)
    parser.add_argument("--font-only", action="store_true", help="Install the Expedition font from its pinned source")
    args = parser.parse_args()
    if args.font_only:
        install_font()
        return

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
