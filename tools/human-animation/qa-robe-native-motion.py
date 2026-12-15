"""Check all 0x201D native-4x frames, edges, and animation transitions."""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x201D-native-4x-v2"
SOURCE = ROOT / "art/human-animation/equipment-0x201D-0x1718-0x13FF-v1/source"


def frame_stats(image: Image.Image, left: int, top: int, density: int) -> dict:
    pixels = np.array(image.convert("RGBA"))
    alpha = pixels[:, :, 3]
    visible = alpha > 128
    yy, xx = np.where(visible)
    if not len(xx):
        raise ValueError("Empty visible frame")
    return {"area": len(xx) / density**2,
            "centerX": float((xx.mean() + left) / density),
            "centerY": float((yy.mean() + top) / density),
            "gray": float(pixels[:, :, :3][visible].mean()),
            "transparentRgb": int(np.count_nonzero(pixels[:, :, :3][alpha == 0]))}


def main() -> None:
    manifest = json.loads((WORK / "0x201D/manifest.json").read_text())
    sequences = defaultdict(list)
    problems = []
    for frame in manifest["frames"]:
        source = Image.open(SOURCE / frame["source"])
        hd = Image.open(WORK / "0x201D" / frame["4x"]["file"])
        if hd.mode != "RGBA" or list(hd.size) != frame["4x"]["size"]:
            problems.append({"key": [frame[k] for k in ("group", "direction", "frame")],
                             "problem": "Invalid 4x PNG mode or dimensions"})
        frame["sourceStats"] = frame_stats(
            source, -frame["centerX"], -frame["height"] - frame["centerY"], 1)
        center = frame["4x"]["center"]
        frame["hdStats"] = frame_stats(
            hd, -center[0], -hd.height - center[1], 4)
        if frame["hdStats"]["transparentRgb"]:
            problems.append({"key": [frame[k] for k in ("group", "direction", "frame")],
                             "problem": "Nonzero RGB under alpha zero"})
        sequences[(frame["group"], frame["direction"])].append(frame)
    edges = []
    for (group, direction), frames in sequences.items():
        frames.sort(key=lambda frame: frame["frame"])
        if len(frames) < 2:
            continue
        for i, a in enumerate(frames):
            b = frames[(i + 1) % len(frames)]
            s1, s2 = a["sourceStats"], b["sourceStats"]
            h1, h2 = a["hdStats"], b["hdStats"]
            residual = math.hypot(
                (h2["centerX"] - h1["centerX"]) - (s2["centerX"] - s1["centerX"]),
                (h2["centerY"] - h1["centerY"]) - (s2["centerY"] - s1["centerY"]),
            )
            area_change = abs(math.log((h2["area"] / s2["area"]) /
                                       (h1["area"] / s1["area"])))
            gray_change = abs(h2["gray"] - h1["gray"])
            item = {"group": group, "direction": direction,
                    "from": a["frame"], "to": b["frame"],
                    "centroidResidual": residual,
                    "relativeAreaChange": area_change,
                    "paintedGrayChange": gray_change}
            edges.append(item)
            if residual > 3 or area_change > 0.5 or gray_change > 25:
                problems.append({"key": [group, direction, a["frame"], b["frame"]],
                                 "problem": "Animation transition threshold exceeded",
                                 "measurements": item})
    report = {"frameCount": len(manifest["frames"]),
              "sequenceCount": len(sequences), "transitionCount": len(edges),
              "maxCentroidResidual": max(x["centroidResidual"] for x in edges),
              "maxRelativeAreaChange": max(x["relativeAreaChange"] for x in edges),
              "maxPaintedGrayChange": max(x["paintedGrayChange"] for x in edges),
              "thresholds": {"centroidResidual": 3,
                             "relativeAreaChange": 0.5,
                             "paintedGrayChange": 25},
              "passed": len(manifest["frames"]) == 1050 and not problems,
              "problems": problems}
    path = WORK / "review/motion-qa.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "problems"}))


if __name__ == "__main__":
    main()
