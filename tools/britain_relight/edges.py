"""Edge diagnostics on the eight pilot albedos. Independent from the model and cut."""

import cv2 as cv
import numpy as np
from PIL import Image


def anomalies(rgba):
    rgb = rgba[:, :, :3].astype(np.float32)
    mask = rgba[:, :, 3] >= 128
    edge = mask & ~cv.erode(
        mask.astype("uint8"), np.ones((5, 5), "uint8"), borderValue=0
    ).astype(bool)
    lum = rgb.mean(2)
    lo, hi = rgb.min(2), rgb.max(2)
    kernel = np.ones((7, 7), np.float32)
    avg = cv.filter2D(
        lum * mask, -1, kernel, borderType=cv.BORDER_CONSTANT
    ) / np.maximum(
        1,
        cv.filter2D(mask.astype(np.float32), -1, kernel, borderType=cv.BORDER_CONSTANT),
    )
    # A neutral spike near the silhouette warrants review. Long, connected
    # highlights on stone bevels and metal bands can also satisfy this test.
    spikes = edge & (lo > 155) & (hi - lo < 35) & (lum - avg > 50)
    _, labels, stats, _ = cv.connectedComponentsWithStats(
        (mask & (lo > 125)).astype("uint8")
    )
    isolated = spikes & (stats[labels, cv.CC_STAT_AREA] <= 12)
    key = (np.minimum(rgb[:, :, 0], rgb[:, :, 2]) - rgb[:, :, 1] > 32) & (
        rgba[:, :, 3] > 0
    )
    return edge, spikes, isolated, key


def inspect_edge(rgba):
    edge, spikes, isolated, key = anomalies(rgba)
    return {
        "edgePixels": int(edge.sum()),
        "suspects": int(spikes.sum()),
        "isolated": int(isolated.sum()),
        "magenta": int(key.sum()),
    }


def compare():
    from generate import OUT, ensure_art_dir, write

    old = OUT.with_name("relight-pilot")
    table = {}
    for file in sorted((OUT / "candidate").glob("*-albedo.png")):
        table[file.name[:4]] = {
            key: inspect_edge(np.array(Image.open(root / "candidate" / file.name)))
            for key, root in [("previous", old), ("clean", OUT)]
        }
    totals = {
        k: {
            m: sum(row[k][m] for row in table.values())
            for m in ("edgePixels", "suspects", "isolated", "magenta")
        }
        for k in ("previous", "clean")
    }
    write(ensure_art_dir(OUT) / "edge-check.json", {"items": table, "totals": totals})
    print(totals)


if __name__ == "__main__":
    compare()
