"""Refresh the workstation's read-only input snapshot. No sprite decoding here."""

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = Path("/Volumes/forrrest-pc-15/UO_ID_Workflow/mul-v1")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def stage():
    doc = json.loads(
        (ROOT / "art/item/britain-hd-inventory/inventory.json").read_bytes()
    )
    base = Path(doc["inputs"]["baseMulRoot"])
    city = doc["scans"]["base"]["city"]
    DEST.mkdir(exist_ok=True)
    manifest = {}
    for stem in ("art", "artidx", "tiledata", "staidx1", "statics1"):
        src = base / (stem + ".mul")
        dst = DEST / src.name
        h = sha(src)
        if not dst.exists() or sha(dst) != h:
            tmp = dst.with_suffix(".partial")
            shutil.copyfile(src, tmp)
            if sha(tmp) != h:
                raise ValueError(src)
            tmp.replace(dst)
        manifest[src.name] = h
    # Server-only placements do not exist in statics1.mul. No save files or accounts are transferred.
    server = [
        [row["graphic"], *p[:4]]
        for row in city["rows"]
        if row["kind"] == "static"
        and row["category"] == "其他静态"
        and not row["excluded"]
        for p in row["placements"]
        if "server" in p[4]
    ]
    info = {
        "mask": city["maskInclusiveIntervalsByY"],
        "server": server,
        "flags": (ROOT / "src/ClassicUO.Assets/TileDataLoader.cs")
        .read_text()
        .split("public enum TileFlag", 1)[1]
        .split("}", 1)[0],
        "layers": (ROOT / "src/ClassicUO.Client/Game/Data/Layers.cs")
        .read_text()
        .split("public enum TooltipLayers", 1)[0],
    }
    dst = DEST / "scope.json"
    dst.write_text(json.dumps(info), encoding="utf8")
    manifest[dst.name] = sha(dst)
    (DEST / "manifest.json").write_text(json.dumps(manifest), encoding="utf8")
    print(sha(DEST / "manifest.json"), len(server))


if __name__ == "__main__":
    stage()
