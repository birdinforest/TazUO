"""Extract the pending order and reference sprites for the offline review."""

import csv
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
CATALOG = ROOT / "art/item"
OUT = CATALOG / "skara-hd-012c-036a-v1"
GAME = ROOT.parent / "UO-Memento/Client/Data Files"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def selection():
    paths = read(ROOT / "workspace.json")["paths"]
    runtime = ROOT / paths["itemHdMaterials"]
    installed = {
        x["graphic"] for x in read(runtime / "manifest.json")["tiles"]
        if x["kind"] == "static" and x.get("albedo")
    }
    authored = {x["graphic"] for x in read(ROOT / "docs/hd-static-registry.json")["items"]}
    seen_start = False
    selected, skipped = [], []
    with (CATALOG / "pending.csv").open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            if not row["key"].startswith("item:"):
                continue
            graphic = int(row["graphic"], 16)
            if not seen_start:
                seen_start = graphic == 0x012B
                continue
            reasons = [
                reason for reason, found in (
                    ("runtime manifest", graphic in installed),
                    ("authored registry", graphic in authored),
                    ("pending HD state", row["hdPath"] or row["hdStatus"]),
                ) if found
            ]
            if reasons:
                skipped.append({"graphic": f"{graphic:04X}", "evidence": reasons})
                continue
            selected.append(f"{graphic:04X}")
            if len(selected) == 500:
                break
    assert len(selected) == 500
    return selected, skipped


def make_board(graphics, items, out):
    cols, rows = 6, (len(graphics) + 5) // 6
    w, h = 208, 280
    board = Image.new("RGB", (cols * w, rows * h), "#262d34")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 15)
    for i, graphic in enumerate(graphics):
        x, y = i % cols * w, i // cols * h
        entry = items[graphic]
        with Image.open(OUT / entry["source"]) as original:
            tile = original.crop(entry["bbox"])
        scale = max(1, min((w - 16) // tile.width, (h - 43) // tile.height, 4))
        tile = tile.resize((tile.width * scale, tile.height * scale), Image.Resampling.NEAREST)
        board.paste(tile, (x + (w - tile.width)//2, y + h - tile.height - 10), tile)
        draw.text((x + 10, y + 9), f"{graphic} {entry['name']}", font=font, fill="#ece6db")
    board.save(out)


def main():
    ids, skipped = selection()
    folders = ["source", "reference-boards", "boards", "sprites", "review"]
    for folder in folders:
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    spec = spec_from_file_location("extract_legacy", ROOT / "tools/house-3d/extract-map-building.py")
    extract = module_from_spec(spec)
    spec.loader.exec_module(extract)
    catalog = CATALOG / "items.jsonl"
    if not catalog.exists():
        catalog = CATALOG / "items.json"
    wanted = set(ids)
    with catalog.open(encoding="utf-8") as file:
        table = {x["graphic"]: x for x in map(json.loads, file) if x["graphic"] in wanted}
    items = {}
    with (GAME / "artidx.mul").open("rb") as idx, (GAME / "art.mul").open("rb") as mul:
        for graphic in ids:
            image = extract.image_for(idx, mul, int(graphic, 16), 0, b"", False).convert("RGBA")
            path = OUT / "source" / f"{graphic}.png"
            image.save(path)
            item = table[graphic]
            bbox = image.getchannel("A").getbbox()
            assert list(image.size) == item["originalArt"]["sizePx"]
            assert bbox is None or list(bbox) == item["originalArt"]["bboxPx"]
            items[graphic] = {
                "name": item.get("name") or "", "size": list(image.size),
                "bbox": list(bbox) if bbox else None, "source": f"source/{graphic}.png",
                "sourceSha256": sha256(path.read_bytes()).hexdigest(),
                "anchor": [22 - image.width // 2, 44 - image.height],
                "tileData": item.get("tiledata", {}), "usage": item.get("usage", {}),
                "animation": item.get("animation", {}), "originalArt": item["originalArt"],
            }
    write(OUT / "items.json", items)
    write(OUT / "selection.json", {
        "source": "art/item/pending.csv", "after": "012B",
        "graphics": ids, "skipped": skipped,
    })
    boards = {}
    for index, start in enumerate(range(0, len(ids), 12), 1):
        graphics = ids[start:start + 12]
        key = f"{index:03d}"
        path = OUT / "reference-boards" / f"{key}.png"
        make_board(graphics, items, path)
        boards[key] = {"graphics": graphics, "original": path.relative_to(OUT).as_posix()}
    write(OUT / "board-plan.json", boards)


if __name__ == "__main__":
    main()
