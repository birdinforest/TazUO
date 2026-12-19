"""PC26 ComfyUI source reader. Only Graphic IDs are accepted from clients."""

import base64
import hashlib
import io
import json
import platform
import re
import struct
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path(r"D:\ComfyUI_windows_portable\UO_MUL")


def snapshot(base):
    manifest = (base / "manifest.json").read_bytes()
    files = json.loads(manifest)
    for name in [
        "art.mul",
        "artidx.mul",
        "tiledata.mul",
        "staidx1.mul",
        "statics1.mul",
        "scope.json",
    ]:
        with (base / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != files[name]:
                raise ValueError("Snapshot mismatch " + name)
    return hashlib.sha256(manifest).hexdigest()


def placements(base, ids, scope):
    found = {k: {} for k in ids}
    mask = {int(y): v for y, v in scope["mask"].items()}
    blocks = {
        (x // 8, y // 8)
        for y, ranges in mask.items()
        for a, b in ranges
        for x in range(a, b + 1)
    }
    with (
        (base / "staidx1.mul").open("rb") as idx,
        (base / "statics1.mul").open("rb") as data,
    ):
        for bx, by in sorted(blocks):
            idx.seek((bx * 512 + by) * 12)
            off, size, _ = struct.unpack("<iii", idx.read(12))
            if off < 0 or size <= 0:
                continue
            data.seek(off)
            for g, dx, dy, z, hue in struct.iter_unpack("<HBBbH", data.read(size)):
                code = f"{g:04X}"
                x, y = bx * 8 + dx, by * 8 + dy
                if code in found and any(a <= x <= b for a, b in mask.get(y, ())):
                    found[code][x, y, z, hue] = {"map"}
    for code, x, y, z, hue in scope["server"]:
        if code in found:
            found[code].setdefault((x, y, z, hue), set()).add("server")
    return {
        k: [[*p, sorted(s)] for p, s in sorted(v.items())] for k, v in found.items()
    }


def extract(base, ids, tile_data):
    if (
        not ids
        or len(ids) > 512
        or any(not re.fullmatch("[0-9A-F]{4}", c) for c in ids)
    ):
        raise ValueError("Invalid Graphic list")
    sha = snapshot(base)
    scope = json.loads((base / "scope.json").read_bytes())
    tiles = tile_data(base / "tiledata.mul", scope["flags"], scope["layers"])[0]
    positions = placements(base, ids, scope)
    output = {"snapshot": sha, "host": platform.node(), "meta": {}, "images": {}}
    for c in ids:
        im, h = original(base, c)
        tile = tiles[int(c, 16)]
        name = " ".join((tile.get("name") or "").split())
        if not name or not positions[c]:
            raise ValueError("Missing game data " + c)
        output["meta"][c] = {
            "file": c + ".png",
            "name": name,
            "tile": tile,
            "placements": positions[c],
            "sourceSize": list(im.size),
            "originalBounds": list(im.getbbox()) if im.getbbox() else None,
            "logicalAnchor": [im.width // 2, im.height - 22],
            "mulSHA256": h,
        }
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        output["images"][c] = base64.b64encode(buf.getvalue()).decode()
    return output


class UOMulExtract:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"graphics": ("STRING", {"default": "13A6"})}}

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")

    CATEGORY = "UO"
    FUNCTION = "run"
    RETURN_TYPES = ()
    OUTPUT_NODE = True

    def run(self, graphics):
        from .catalog_data import tile_data

        result = extract(BASE, graphics.split(","), tile_data)
        return {"ui": {"uo_sources": [json.dumps(result)]}}


def original(base, code):
    with (base / "artidx.mul").open("rb") as ix:
        ix.seek((int(code, 16) + 0x4000) * 12)
        off, length, _ = struct.unpack("<iii", ix.read(12))
    if off < 0 or length < 8:
        raise ValueError(f"Missing art {code}")
    with (base / "art.mul").open("rb") as art:
        art.seek(off)
        data = art.read(length)
    w, h = struct.unpack_from("<HH", data, 4)
    if not (0 < w <= 4096 and 0 < h <= 4096):
        raise ValueError(code)
    frame = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        pos = 8 + 2 * (h + struct.unpack_from("<H", data, 8 + 2 * y)[0])
        x = 0
        while True:
            skip, n = struct.unpack_from("<HH", data, pos)
            pos += 4
            if not (skip or n):
                break
            x += skip
            if x + n > w:
                raise ValueError(f"Malformed art {code}")
            raw = np.frombuffer(data, "<u2", n, pos)
            rgb = np.stack([(raw >> b) & 31 for b in (10, 5, 0)], axis=-1)
            frame[y, x : x + n, :3] = (rgb << 3) | (rgb >> 2)
            frame[y, x : x + n, 3] = (raw != 0) * 255
            pos += 2 * n
            x += n
    return Image.fromarray(frame), hashlib.sha256(data).hexdigest()
