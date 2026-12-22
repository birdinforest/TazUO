"""Decode unedited offline client frames. Each run has a unique working directory."""

import gzip
import sys

from generate import OUT, ROOT, ensure_art_dir
from PIL import Image


def unpack(run, label=None):
    directory = ROOT / "bin/relight-qa" / run
    assert (
        directory.parent == ROOT / "bin/relight-qa"
        and "bad=0" in (directory / "scene.txt").read_text()
    )
    qa = ensure_art_dir(OUT / "qa")
    for path in directory.glob("*-composite-2304x960.rgba.gz"):
        time = "day" if "-720-" in path.name else "night"
        im = Image.frombytes(
            "RGBA", (2304, 960), gzip.decompress(path.read_bytes())
        ).convert("RGB")
        im.save(qa / f"{label or run}-{time}.png", compress_level=2)


if __name__ == "__main__":
    for run in sys.argv[1:]:
        unpack(run)
