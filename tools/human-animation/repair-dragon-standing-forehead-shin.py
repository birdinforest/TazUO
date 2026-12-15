"""Restore two painted areas clipped by the source alpha in 0x003D g01 d2 f00."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "art/human-animation/dragon-all-actions-0x003D-0x0249-v2"
GRAPHIC = "0x003D"
NAME = "0x003D-g01-d2-f00.png"
VERSION = "7.0.2-board-standing-forehead-shin-repair.1"
AREAS = {
    "forehead": [(15, 130), (139, 130), (139, 168), (80, 168), (15, 161)],
    "hind_shin": [(290, 452), (325, 452), (327, 503), (286, 503)],
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    manifest_path = PACK / GRAPHIC / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    assert manifest["assetVersion"] == "7.0.1-board-all-actions-thigh-repair.1"
    row = next(row for row in manifest["frames"] if
               (row["group"], row["direction"], row["frame"]) == (1, 2, 0))
    assert row["boardCrop"] == [24, 598, 464, 340]
    backup = PACK / "versions/pre-forehead-shin-repair"
    backup.mkdir(parents=True, exist_ok=True)
    for density in (2, 4):
        source = PACK / GRAPHIC / row[f"{density}x"]["file"]
        shutil.copy2(source, backup / f"{GRAPHIC}-g01-d2-f00-{density}x.png")
    shutil.copy2(manifest_path, backup / "manifest.json")
    exception_path = PACK / row["maskException"]["file"]
    shutil.copy2(exception_path, backup / "mask-exception.png")

    # The existing board is the source of all newly visible color and alpha.
    with Image.open(PACK / row["board"]) as file:
        board = file.convert("RGBA").resize((1024, 1024), Image.Resampling.LANCZOS)
    x, y, width, height = row["boardCrop"]
    painted = np.asarray(board.crop((x, y, x + width, y + height)).resize(
        tuple(row["4x"]["size"]), Image.Resampling.LANCZOS))
    with Image.open(backup / f"{GRAPHIC}-g01-d2-f00-4x.png") as file:
        before = np.asarray(file.convert("RGBA"))
    assert painted.shape == before.shape
    source_path = ROOT / "art/human-animation/player-hd-v1/source/dragon-unmounted/group-01/direction-2/frame-00.png"
    with Image.open(source_path) as file:
        source_alpha = np.asarray(file.convert("RGBA").getchannel("A").resize(
            tuple(row["4x"]["size"]), Image.Resampling.NEAREST))
    with Image.open(exception_path) as file:
        old_extra = np.asarray(file.convert("L"))
    after = before.copy()
    new_extra = np.zeros(before.shape[:2], np.uint8)
    counts = {}
    for name, polygon in AREAS.items():
        bounds = np.zeros(before.shape[:2], np.uint8)
        cv2.fillPoly(bounds, [np.array(polygon, np.int32)], 255)
        add = (bounds > 0) & (source_alpha == 0) & (before[..., 3] == 0) & (painted[..., 3] >= 80)
        new_extra[add] = painted[add, 3]
        after[add] = painted[add]
        counts[name] = int(np.count_nonzero(add))
    assert 1000 <= counts["forehead"] <= 2500, counts
    assert 100 <= counts["hind_shin"] <= 600, counts
    assert not np.any(new_extra[old_extra > 0])
    assert not np.any(after[before[..., 3] > 0] != before[before[..., 3] > 0])
    Image.fromarray(after).save(PACK / GRAPHIC / row["4x"]["file"])
    Image.fromarray(after).resize(tuple(row["2x"]["size"]), Image.Resampling.BOX).save(
        PACK / GRAPHIC / row["2x"]["file"])
    combined = np.maximum(old_extra, new_extra)
    Image.fromarray(combined, "L").save(exception_path)
    row["maskException"]["sha256"] = sha(exception_path)
    row["maskException"]["added4xPixels"] = int(np.count_nonzero(combined))
    manifest["assetVersion"] = VERSION
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    report = {"graphic": GRAPHIC, "group": 1, "direction": 2, "frame": 0,
              "version": VERSION, "regions4x": AREAS, "newPixels4x": counts,
              "sourceBoard": row["board"], "sourceBoardSha256": sha(PACK / row["board"]),
              "before4xSha256": sha(backup / f"{GRAPHIC}-g01-d2-f00-4x.png"),
              "after4xSha256": sha(PACK / GRAPHIC / row["4x"]["file"]),
              "maskExceptionSha256": sha(exception_path)}
    (PACK / "0x003D-standing-d2-forehead-shin-repair.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(f"Repaired forehead {counts['forehead']} and hind shin {counts['hind_shin']} pixels")


if __name__ == "__main__":
    main()
