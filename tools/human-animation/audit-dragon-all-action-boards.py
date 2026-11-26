"""Measure source-silhouette paint coverage and disconnected component loss."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def audit(workspace: Path, output: Path):
    plan = json.loads((output / "0x003D-board-plan.json").read_text())
    source_dir = workspace / "source"
    rows = []
    for board in plan["boards"]:
        path = output / board["paintedBoard"]
        if not path.is_file():
            rows.extend({"boardId": board["boardId"], "cellIndex": c["cellIndex"],
                         "missingBoard": True} for c in board["cells"])
            continue
        with Image.open(path) as painted:
            rgba = np.asarray(painted.convert("RGBA").resize((1024, 1024), Image.Resampling.LANCZOS))
        for cell in board["cells"]:
            with Image.open(source_dir / cell["sourceFile"]) as src:
                source = np.asarray(src.convert("RGBA"))
            x, y, w, h = cell["crop"]
            crop = Image.fromarray(rgba[y:y+h, x:x+w]).resize(
                (cell["width"] * 4, cell["height"] * 4), Image.Resampling.LANCZOS)
            art_alpha = np.asarray(crop)[..., 3]
            source_alpha = source[..., 3] > 0
            painted_mask = art_alpha >= 192
            source_4x = np.repeat(np.repeat(source_alpha, 4, axis=0), 4, axis=1)
            coverage = float(np.mean(painted_mask[source_4x]))
            n, labels, stats, _ = cv2.connectedComponentsWithStats(source_alpha.astype(np.uint8))
            components = []
            for label in range(1, n):
                if stats[label, cv2.CC_STAT_AREA] < 5:
                    continue
                pixels = np.repeat(np.repeat(labels == label, 4, axis=0), 4, axis=1)
                components.append({"sourcePixels": int(stats[label, cv2.CC_STAT_AREA]),
                                   "coverage": round(float(painted_mask[pixels].mean()), 6)})
            rows.append({"boardId": board["boardId"], "layout": board["layout"],
                         "group": cell["group"], "direction": cell["direction"],
                         "frame": cell["frame"], "cellIndex": cell["cellIndex"],
                         "coverage": round(coverage, 6), "components": components})
    scores = [row["coverage"] for row in rows if "coverage" in row]
    summary = {"paintedBoards": sum((output / b["paintedBoard"]).is_file() for b in plan["boards"]),
               "plannedBoards": plan["boardCount"], "paintedCells": len(scores),
               "plannedCells": plan["frameCount"],
               "meanCoverage": round(float(np.mean(scores)), 6) if scores else None,
               "below80": sum(score < .80 for score in scores),
               "below85": sum(score < .85 for score in scores),
               "below90": sum(score < .90 for score in scores)}
    report = {"summary": summary, "cells": rows}
    (output / "0x003D-board-audit.json").write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    for row in sorted((r for r in rows if "coverage" in r), key=lambda r: r["coverage"])[:35]:
        print(f"{row['coverage']:.3f} {row['boardId']} g{row['group']:02d} d{row['direction']} f{row['frame']:02d} cell {row['cellIndex']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audit(args.workspace, args.output)
