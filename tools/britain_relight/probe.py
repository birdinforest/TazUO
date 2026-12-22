"""Per-ID visibility probe, confined to the offline lab. Restore verified assets after each pass."""

import os
import subprocess
import sys

from export import OUT, ROOT, install, load
from PIL import Image

# Diagnostic colors are only used to locate pixels in separate probe frames.
colors = {
    "0862": (255, 0, 0),
    "0863": (0, 255, 0),
    "0864": (0, 0, 255),
    "0865": (255, 0, 255),
    "0064": (255, 255, 0),
    "0597": (0, 255, 255),
    "0E77": (255, 0, 0),
    "3A97": (255, 255, 255),
}
cams = {
    "plaza": (2999, 1017),
    "dock": (3038, 996),
    "house": (3012, 1013),
    "yard": (2992, 1021),
}


def take(tag, scene, frames):
    root = ROOT / "bin/relight-qa"
    label = f"clean49-{tag}-{scene}"
    cx, cy = cams[scene]
    cache = root / ("cache-" + label)
    cache.mkdir(exist_ok=True)
    env = dict(
        os.environ,
        P3_BIN="p48art",
        P3_FIXED="1",
        P3_FAR="0",
        QA_X=str(cx),
        QA_Y=str(cy),
        TAZUO_HD_CACHE=str(cache),
    )
    subprocess.run(
        [
            "python3",
            "-B",
            str(root / "run.py"),
            f"{label}:240,0,0,{frames},2304,960,70,0",
        ],
        env=env,
        check=True,
    )
    from capture import unpack

    unpack(label, f"{tag}-{scene}")


if __name__ == "__main__":
    dst = OUT / "candidate"
    folder = ROOT / "bin/relight-qa/p48art-bin/Data/WorldMaterials/SkaraHD"
    for tag in sys.argv[1:]:
        install(dst)
        try:
            probe = tag in ("mask", "dark", "hue")
            if probe:
                for t in load(dst / "world-statics.json")["tiles"]:
                    im = Image.open(dst / t["albedo"])
                    solid = Image.new(
                        "RGB",
                        im.size,
                        (0, 0, 0)
                        if tag == "dark"
                        else (255, 255, 255)
                        if tag == "hue"
                        else colors[f"{t['graphic']:04X}"],
                    )
                    solid.putalpha(im.getchannel("A"))
                    solid.save(folder / t["albedo"])
            for scene in ["plaza"] if tag == "hue" else cams:
                take(tag, scene, 30 if probe else 60)
        finally:
            install(dst)
