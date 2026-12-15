"""Read the base Sosaria MUL inputs used by the Britain inventory."""
import json
from functools import cache
from mmap import ACCESS_READ, mmap
from pathlib import Path
from struct import unpack_from

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "art/item/britain-hd-inventory/inventory.json"
WORKSPACE = json.loads((ROOT / "workspace.json").read_text())["paths"]
PREVIOUS = ROOT / WORKSPACE["itemHdMaterials"]
LEVELS = (44, 88, 176, 252)
FILL = {0x0066, 0x0244}
CORNER = ((0, 0), (1, 0), (0, 1), (1, 1))
SIDES = ((-1, 0), (1, 0), (0, -1), (0, 1))
INDEX = "<iii"


def rgb555(values):
    channels = np.stack([(values >> shift) & 31 for shift in (10, 5, 0)], axis=-1)
    return ((channels << 3) | (channels >> 2)).astype("uint8")


def level_file(name, pixels):
    if not name or pixels == 176:
        return name
    return f"{Path(name).stem}-{pixels}.png"


class Inputs:
    def __init__(self, data=None):
        inventory = json.loads(INVENTORY.read_text())
        self.bounds = inventory["boundsXYInclusive"]["city"]
        self.rows = {
            int(row["graphic"], 16): row for row in inventory["scans"]["base"]["city"]["rows"]
            if row["kind"] == "land" and not row["excluded"] and row["status"] in {"missing", "shared"}
        }
        assert len(self.rows) == 77 and FILL <= self.rows.keys()
        self.data = Path(data or inventory["inputs"]["baseMulRoot"])
        self.land_meta = (self.data / "tiledata.mul").read_bytes()
        sizes = [s for s in (8, 4) if (len(self.land_meta) - 512 * (4 + 32 * (s + 22))) % (4 + 32 * (s + 33)) == 0]
        assert len(sizes) == 1
        self.flag_bytes, = sizes
        self.records = {}
        for name in ("map1.mul", "art.mul", "artidx.mul", "texmaps.mul", "texidx.mul"):
            with (self.data / name).open("rb") as file:
                self.records[name] = mmap(file.fileno(), 0, access=ACCESS_READ)
        assert len(self.records["map1.mul"]) == 7168 // 8 * (4096 // 8) * 196

    @cache
    def meta(self, graphic):
        s = self.flag_bytes
        group, within = divmod(graphic, 32)
        pos = (4 + 32 * (s + 22)) * group + 4 + within * (s + 22)
        return unpack_from("<H", self.land_meta, pos + s)[0], self.land_meta[pos+s+2:pos+s+22].split(b"\0")[0].decode("latin1")

    @cache
    def cell(self, x, y):
        block = (x // 8) * (4096 // 8) + y // 8
        index = y % 8 * 8 + x % 8
        return unpack_from("<Hb", self.records["map1.mul"], block * 196 + 4 + index * 3)

    def corners(self, x, y):
        return [self.cell(x+dx, y+dy)[1] for dx, dy in CORNER]

    def is_slope(self, x, y, graphic):
        texid, _ = self.meta(graphic)
        if not texid or self.texture(texid) is None:
            return False
        return any(self.cell(x+u+dx, y+v+dy)[1] != self.cell(x+u, y+v)[1]
                   for u, v in CORNER for dx, dy in SIDES)

    @cache
    def art(self, graphic):
        if graphic * 12 + 12 > len(self.records["artidx.mul"]):
            return None
        offset, length, _ = unpack_from(INDEX, self.records["artidx.mul"], graphic * 12)
        if offset < 0 or length < 2024:
            return None
        values = np.frombuffer(self.records["art.mul"], "<u2", count=1012, offset=offset)
        array = np.zeros((44, 44, 4), dtype="uint8")
        y, x = np.indices((44, 44))
        first = np.where(y < 22, 21 - y, y - 22)
        diamond = (first <= x) & (x < 44 - first)
        array[diamond, :3] = rgb555(values)
        array[diamond, 3] = 255
        return Image.fromarray(array)

    @cache
    def texture(self, texid):
        if not texid or texid * 12 + 12 > len(self.records["texidx.mul"]):
            return None
        offset, length, large = unpack_from(INDEX, self.records["texidx.mul"], texid * 12)
        n = 128 if large else 64
        if offset < 0 or length < n*n*2:
            return None
        raw = self.records["texmaps.mul"]
        values = np.frombuffer(raw, "<u2", count=n*n, offset=offset).reshape(n, n)
        return Image.fromarray(rgb555(values))

    def placements(self, graphic):
        row = self.rows[graphic]
        for x, y, z, _, _ in row["placements"]:
            assert self.cell(x, y) == (graphic, z), (x, y, graphic, self.cell(x,y))
            yield x, y, z
