"""Dressed QA-only map overlay. No writes to the original map or game install."""

import gzip
import os
import shutil
import struct
import subprocess
import tempfile
import uuid
from pathlib import Path

import city_proof as lab
import cv2 as cv
import numpy as np
from contours import ROOT, SOURCE, g, read
from PIL import Image


def stage(folder, items):
    source = lab.ROOT.parent / "UO-Memento/Client/Data Files"
    for f in source.iterdir():
        if f.name in ("staidx1.mul", "statics1.mul", "animdata.mul"):
            shutil.copyfile(f, folder / f.name)
        else:
            (folder / f.name).symlink_to(f)
    # Hold lantern 5778 at frame zero only in the isolated exhibit.
    with (folder / "animdata.mul").open("r+b") as anim:
        pos = 0x5778 * 68 + (0x5778 // 8 + 1) * 4
        anim.seek(pos)
        if anim.read(4) != bytes([0, 1, 2, 1]):
            raise ValueError("Unexpected lantern animation")
        anim.seek(pos)
        anim.write(bytes(4))
    # First row is the 3 pilot objects, then two groups of five.
    slots = [
        (-5, 1),
        (-2, -2),
        (1, -5),
        (-4, 6),
        (-2, 4),
        (0, 2),
        (2, 0),
        (4, -2),
        (-1, 9),
        (1, 7),
        (3, 5),
        (5, 3),
        (7, 1),
    ]
    positions = []
    with (
        (folder / "staidx1.mul").open("r+b") as idx,
        (folder / "statics1.mul").open("r+b") as mul,
    ):
        # Clear only display blocks of the scratch index so trees and roofs
        # cannot occlude the test pieces. Leave the underlying terrain intact.
        for bx in range(372, 379):
            for by in range(124, 131):
                idx.seek((bx * 512 + by) * 12)
                idx.write(struct.pack("<iii", -1, 0, 0))
        for item, (dx, dy) in zip(items, slots, strict=True):
            x, y = 2999 + dx, 1017 + dy
            height = 5 if item["id"] in ("540C", "18C7") else 1
            key = (x // 8 * 512 + y // 8) * 12
            idx.seek(key)
            off, n, flag = struct.unpack("<iii", idx.read(12))
            chunk = b""
            if off >= 0 and n > 0:
                mul.seek(off)
                chunk = mul.read(n)
            chunk += struct.pack("<HBBbH", int(item["id"], 16), x % 8, y % 8, height, 0)
            offset = mul.seek(0, 2)
            mul.write(chunk)
            idx.seek(key)
            idx.write(struct.pack("<iii", offset, len(chunk), flag))
            positions.append([item["id"], x, y, height, 0])
    return positions


def display():
    out = g.ensure_art_dir(ROOT / "display")
    items = read(ROOT / "record.json")["items"]
    lab.APP = lab.LAB / "p53art-bin"
    lab.PACK = lab.APP / "Data/WorldMaterials/SkaraHD"
    lab.CITY = ROOT
    with tempfile.TemporaryDirectory(dir=lab.LAB) as tmp:
        folder = Path(tmp)
        positions = stage(folder, items)
        script = (lab.LAB / "run.py").read_text()
        original = "str(root.parent/'UO-Memento/Client/Data Files')"
        assert script.count(original) == 1
        runner = lab.LAB / f"display-{uuid.uuid4().hex}.py"
        runner.write_text(script.replace(original, repr(tmp)))
        runs = {}
        try:
            for tag in ["live", "v3", "base", "black", "white"]:
                if tag == "v3":
                    lab.install("live")
                    for i in items:
                        for file in i["sha256"]:
                            shutil.copyfile(
                                SOURCE / "candidate" / file, lab.PACK / file
                            )
                else:
                    lab.install(tag)
                label = f"p53-display-{tag}-{uuid.uuid4().hex[:6]}"
                cache = lab.LAB / ("cache-" + label)
                cache.mkdir()
                env = dict(
                    os.environ,
                    P3_BIN="p53art",
                    P3_FIXED="1",
                    P3_FAR="0",
                    QA_X="2999",
                    QA_Y="1017",
                    TAZUO_HD_CACHE=str(cache),
                )
                subprocess.run(
                    ["python3", "-B", str(runner), f"{label}:240,0,0,60,2304,960,70,0"],
                    env=env,
                    check=True,
                )
                d = lab.LAB / label
                assert "bad=0" in (d / "scene.txt").read_text()
                runs[tag] = label
                for frame, minute, name in [(99, 720, tag), (129, 0, "night")]:
                    if minute == 0 and tag != "live":
                        continue
                    path = d / f"{frame}-2999-1017-{minute}-composite-2304x960.rgba.gz"
                    im = Image.frombytes(
                        "RGBA", (2304, 960), gzip.decompress(path.read_bytes())
                    ).convert("RGB")
                    im.save(out / f"{name}.png", compress_level=1)
        finally:
            runner.unlink()
            lab.install("live")
        for item in items:
            for f, digest in item["sha256"].items():
                assert g.sha((lab.PACK / f).read_bytes()) == digest
        diff = cv.absdiff(
            *[cv.imread(str(out / f"{key}.png")) for key in ["black", "white"]]
        )
        mask = (diff.min(2) > 62).astype("uint8")
        marks = cv.imread(str(out / "live.png"))
        stats = {}
        for code, x, y, height, _ in positions:
            u = 1152 + 44 * (x - 2999 - y + 1017)
            v = 480 + 44 * (x - 2999 + y - 1017)
            left, right = (-120, 130) if code in ("540C", "18C7") else (-86, 86)
            clip = mask[v - 214 : v + 41, u + left : u + right]
            stats[code] = int(clip.sum())
            ring = cv.dilate(clip, np.ones((7, 7), np.uint8)) - cv.dilate(
                clip, np.ones((3, 3), np.uint8)
            )
            marks[v - 214 : v + 41, u + left : u + right][ring > 0] = [65, 201, 255]
            for color, thickness in [((0, 0, 0), 4), ((142, 232, 255), 1)]:
                cv.putText(
                    marks,
                    code,
                    (u - 26, v + 62),
                    cv.FONT_HERSHEY_SIMPLEX,
                    0.58,
                    color,
                    thickness,
                    cv.LINE_AA,
                )
        cv.imwrite(str(out / "marked.png"), marks)
        print(stats)
        g.write(
            out / "verification.json",
            {"placements": positions, "runs": runs, "responses": stats},
        )


if __name__ == "__main__":
    display()
