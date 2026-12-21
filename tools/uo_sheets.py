"""Render equal-scale comparison cards and contact sheets, never alter the assets."""

import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def read(p):
    return json.loads(p.read_bytes())


def save(p, d):
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)


def font():
    for f in [
        "C:/Windows/Fonts/arialbd.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]:
        if Path(f).exists():
            return ImageFont.truetype(f, 17)
    return ImageFont.load_default()


def make_card(source, candidate, caption, extent, previous=None):
    pair = [Image.open(p).convert("RGBA") for p in (source, candidate)]
    pair[0] = pair[0].resize(
        tuple(4 * z for z in pair[0].size), Image.Resampling.NEAREST
    )
    if previous:
        pair.insert(1, Image.open(previous).convert("RGBA"))
        caption = "ORIGINAL  |  REJECTED  |  NEW     " + caption
    w, h = extent
    factor = min(
        (w - 14) / max(im.width for im in pair),
        (h - 12) / max(im.height for im in pair),
        3,
    )
    card = Image.new("RGB", (len(pair) * w, h + 32), "#18222a")
    draw = ImageDraw.Draw(card)
    draw.text((8, 6), caption, font=font(), fill="white")
    for i, im in enumerate(pair):
        size = [max(1, round(z * factor)) for z in im.size]
        im = im.resize(
            size, Image.Resampling.NEAREST if not i else Image.Resampling.LANCZOS
        )
        draw.rectangle((w * i + 2, 31, w * (i + 1) - 2, h + 29), fill="#474d54")
        card.paste(im, (i * w + (w - im.width) // 2, 30 + (h - im.height) // 2), im)
    return card


def build(root, sub="sheets", overrides=None):
    folder = root / "sprites"
    dest = root / sub
    dest.mkdir(exist_ok=True)
    meta = read(folder / "input/metadata.json")
    report = read(folder / "report.json")
    groups = {c: g for g, v in report["groups"].items() for c in v["pieces"]}
    buckets = {}
    cards = {}
    for c in report["ids"]:
        name = meta[c]["name"]
        g = groups.get(c)
        key = g or (
            "cards"
            if name == "tarot"
            else "stone"
            if name in ("rock", "rocks")
            else "props"
        )
        if not g and max(meta[c]["sourceSize"]) > 90:
            key = "large"
        buckets.setdefault(key, []).append(c)
        cand = (overrides or {}).get(c, folder / "4x" / (c + ".png"))
        extent = (256, 480) if g or key == "large" else (192, 200)
        card = make_card(
            folder / "input" / (c + ".png"), cand, c + "   " + name, extent
        )
        card.save(dest / (c + ".png"))
        cards[c] = card
    sheets = []
    for key, codes in buckets.items():
        cols = 2 if key in ("cards", "large") or key in groups.values() else 3
        cap = cols * cols
        for j in range(0, len(codes), cap):
            chunk = codes[j : j + cap]
            w, h = cards[chunk[0]].size
            n = min(cols, len(chunk))
            grid = Image.new("RGB", (w * n, h * math.ceil(len(chunk) / n)), "#18222a")
            for k, c in enumerate(chunk):
                grid.paste(cards[c], (k % n * w, k // n * h))
            name = f"grid-{len(sheets) + 1}.png"
            grid.save(dest / name)
            sheets.append({"file": name, "ids": chunk, "category": key})
    if not overrides:
        for key in report["groups"]:
            job = folder / "jobs" / key
            make_card(
                job / "native_group.png", job / "rejoined.png", key, (480, 600)
            ).save(dest / (key + ".png"))
    save(
        dest / "index.json",
        {
            "sheets": sheets,
            "sha256": {
                f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                for f in dest.glob("*.png")
            },
        },
    )
    return dest


def comparison_cards(root, proof=None):
    """Pack a maximum of ten equal-scale pairs per request, keeping tall pairs together."""
    folder = root / "sprites"
    report = read(folder / "report.json")
    ids = report["ids"]
    if (
        not ids
        or len(set(ids)) != len(ids)
        or report["errors"]
        or set(report["checks"]) != set(ids)
    ):
        raise ValueError("Incomplete report")
    cards = {}
    meta = read(folder / "input/metadata.json")
    for code in ids:
        src = folder / "input" / (code + ".png")
        png = folder / "4x" / src.name
        row = report["checks"][code]
        if hashlib.sha256(png.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError("Candidate changed: " + code)
        with Image.open(src) as orig:
            tall = orig.height > 90
        cards[code] = make_card(
            src,
            png,
            code + "   " + meta[code]["name"],
            (256, 480) if tall else (208, 216),
            (proof or {}).get(code, {}).get("before"),
        )
    return cards


def compact(root, dest):
    return compact_many([root], dest)


def compact_many(roots, dest, proof=None):
    dest.mkdir(parents=True, exist_ok=True)
    cards = {}
    for root in roots:
        part = comparison_cards(root, proof)
        if part.keys() & cards.keys():
            raise ValueError("Duplicate item on sheet")
        cards.update(part)
    ids = list(cards)
    sheets, hashes = [], {}
    for start in range(0, len(ids), 10):
        chunk = sorted(ids[start : start + 10], key=lambda c: -cards[c].height)
        rows = []
        for code in chunk:
            card = cards[code]
            if not rows or sum(i.width for i in rows[-1]) + card.width > 1450:
                rows.append([])
            rows[-1].append(card)
        grid = Image.new(
            "RGB",
            (
                max(sum(i.width for i in r) for r in rows),
                sum(r[0].height for r in rows),
            ),
            "#18222a",
        )
        y = 0
        for row in rows:
            x = 0
            for card in row:
                grid.paste(card, (x, y))
                x += card.width
            y += row[0].height
        name = f"batch-{len(sheets) + 1}.png"
        grid.save(dest / name)
        hashes[name] = hashlib.sha256((dest / name).read_bytes()).hexdigest()
        sheets.append({"file": name, "ids": chunk})
    save(dest / "index.json", {"sheets": sheets, "sha256": hashes})
    return dest
