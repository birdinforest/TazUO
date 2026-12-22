"""Run a fixed survey on the local offline Metal harness. No changes to Release or the approved pilot."""

import gzip
import os
import shutil
import subprocess
import sys

import cv2 as cv
import numpy as np
from city import CITY, ROOT, g
from PIL import Image

LAB = ROOT / "bin/relight-qa"
APP = LAB / "p50art-bin"
PACK = APP / "Data/WorldMaterials/SkaraHD"
POSES = [
    (2999, 1017, 0),
    (3038, 996, 0),
    (2976, 1025, 0),
    (2979, 1001, 0),
    (2934, 995, 0),
    (2936, 1012, 0),
    (2938, 1028, 0),
    (2949, 1038, 0),
    (2957, 1033, 0),
    (2956, 1063, 0),
    (2949, 1108, 0),
    (3035, 1106, 0),
    (3039, 1056, 5),
    (3012, 1013, 5),
    (3020, 1017, 0),
    (3009, 1085, -40),
]


def build():
    src = (LAB / "controller.cs").read_text()
    point = 'int x=EnvInt("QA_X",2999),y=EnvInt("QA_Y",1017);'
    assert point in src
    array = ",".join(f"({x},{y},{z})" for x, y, z in POSES)
    src = (
        src.replace(
            point,
            "var (x,y,z)=new (int,int,int)[]{"
            + array
            + "}[Math.Min((n-_warm)/30,"
            + str(len(POSES) - 1)
            + ")];",
        )
        .replace(
            "SetInWorldTile((ushort)x,(ushort)y,0);",
            "SetInWorldTile((ushort)x,(ushort)y,(sbyte)z);",
        )
        .replace("lp.Minute=n==_warm?720:0;", 'lp.Minute=EnvInt("CITY_TIME",720);')
    )
    (LAB / "survey.cs").write_text(src)
    t = (
        (LAB / "route.targets")
        .read_text()
        .replace("/controller.cs", "/survey.cs")
        .replace("/p48art-bin/", "/p50art-bin/")
    )
    (LAB / "survey.targets").write_text(t)
    PACK.mkdir(parents=True, exist_ok=True)
    for name in ("WorldModels", "HDAnimations"):
        (APP / "Data" / name).mkdir(exist_ok=True)
    shutil.copyfile(
        LAB / "p48art-bin/ClassicUO.Renderer.dll", APP / "ClassicUO.Renderer.dll"
    )
    subprocess.run(
        [
            "dotnet",
            "build",
            "src/ClassicUO.Client",
            "-c",
            "Release",
            "-r",
            "osx-arm64",
            "--no-restore",
            "--no-dependencies",
            "-p:RunAnalyzers=false",
            "-p:DebugType=None",
            "-p:CustomAfterMicrosoftCommonTargets=" + str(LAB / "survey.targets"),
            "-t:PrepareResources,Compile",
        ],
        check=True,
    )


def install(tag):
    assert PACK.resolve() == PACK
    if tag == "base":
        g.write(
            PACK / "manifest.json",
            {
                "version": 1,
                "map": 0,
                "period": 4,
                "bounds": [6888, 180, 6959, 259],
                "materials": {},
                "tiles": [],
            },
        )
        g.write(PACK / "world-statics.json", {"version": 1, "tiles": []})
        return
    for p in (CITY / "candidate").iterdir():
        if (
            p.suffix == ".png"
            and p.name.endswith("-albedo.png")
            and tag in ("black", "white")
        ):
            im = Image.open(p)
            flat = Image.new("RGB", im.size, tag)
            flat.putalpha(im.getchannel("A"))
            flat.save(PACK / p.name)
        elif p.suffix in (".json", ".png"):
            shutil.copyfile(p, PACK / p.name)


def run(tag):
    import uuid

    label = "city50-" + tag + "-" + uuid.uuid4().hex[:6]
    cache = LAB / ("cache-" + label)
    cache.mkdir()
    out = g.ensure_art_dir(CITY / "scenes")
    install(tag)
    env = dict(
        os.environ,
        P3_BIN="p50art",
        P3_FIXED="1",
        P3_FAR="0",
        CITY_TIME="0" if tag == "night" else "720",
        TAZUO_HD_CACHE=str(cache),
    )
    subprocess.run(
        [
            "python3",
            "-B",
            str(LAB / "run.py"),
            f"{label}:240,0,0,{30 * len(POSES)},2304,960,70,0",
        ],
        env=env,
        check=True,
    )
    directory = LAB / label
    assert "bad=0" in (directory / "scene.txt").read_text()
    files = sorted(
        directory.glob("*-composite-2304x960.rgba.gz"),
        key=lambda p: int(p.name.split("-")[0]),
    )
    assert len(files) == len(POSES)
    for i, path in enumerate(files):
        assert tuple(map(int, path.name.split("-")[1:3])) == POSES[i][:2]
        im = Image.frombytes(
            "RGBA", (2304, 960), gzip.decompress(path.read_bytes())
        ).convert("RGB")
        im.save(out / f"{tag}-{i}.png", compress_level=1)
    g.write(
        out / f"{tag}.json",
        {
            "run": label,
            "poses": POSES,
            "client": g.sha((APP / "TazUO.dll").read_bytes()),
            "renderer": g.sha((APP / "ClassicUO.Renderer.dll").read_bytes()),
        },
    )


def mark():
    out = CITY / "scenes"
    stats = []
    for i, pos in enumerate(POSES):

        def load(t, i=i):
            return cv.imread(str(out / f"{t}-{i}.png"))

        a = load("base")
        b = load("live")
        m = (cv.absdiff(load("black"), load("white")).min(2) > 62).astype("uint8")
        m[:32] = 0
        m = cv.morphologyEx(m, cv.MORPH_OPEN, np.ones((2, 2), np.uint8))
        stats.append({"position": pos, "pixels": int(m.sum())})
        marked = b.copy()
        ring = cv.dilate(m, np.ones((7, 7), np.uint8)) - cv.dilate(
            m, np.ones((3, 3), np.uint8)
        )
        marked[ring > 0] = [64, 203, 255]
        for name, frame in [
            ("before", a),
            ("after", b),
            ("marked", marked),
            ("midnight", load("night")),
        ]:
            cv.imwrite(
                str(out / f"{name}-{i}.jpg"), frame, [cv.IMWRITE_JPEG_QUALITY, 92]
            )
    g.write(out / "coverage.json", stats)


if __name__ == "__main__":
    for step in sys.argv[1:]:
        if step == "build":
            build()
        elif step == "mark":
            mark()
        elif step in ("base", "live", "black", "white", "night"):
            try:
                run(step)
            finally:
                if step in ("black", "white"):
                    install("live")
        else:
            raise ValueError(step)
