"""Export 1:1 light/dark QA boards and isolated scene captures for the v4 test."""

import sys

from contours import DST, ROOT, SOURCE, g, read
from PIL import Image, ImageDraw


def boards(stage):
    rows = read(ROOT / ("pilot.json" if stage == "pilot" else "record.json"))["items"]
    for r in rows:
        c = r["id"]
        name = c + "-albedo.png"
        old = Image.open(SOURCE / "candidate" / name)
        new = Image.open(DST / name)
        w, h = new.size
        sheet = Image.new("RGB", (2 * w + 24, 2 * h + 46), "#29313c")
        draw = ImageDraw.Draw(sheet)
        for i, (label, im) in enumerate([("V3", old), ("V4", new)]):
            x = 8 + i * (w + 8)
            draw.text((x, 7), c + "   " + label, fill="white")
            for j, bg in enumerate(["#141c26", "#eeeade"]):
                y = 30 + j * (h + 8)
                draw.rectangle((x, y, x + w - 1, y + h - 1), fill=bg)
                sheet.paste(im, (x, y), im)
        sheet.save(ROOT / c / "proof.png")


def capture(steps):
    import gzip
    import os
    import shutil
    import subprocess
    import uuid

    import city_proof as lab

    items = read(ROOT / "record.json")["items"]
    lab.CITY = ROOT
    lab.APP = lab.LAB / "p53art-bin"
    lab.PACK = lab.APP / "Data/WorldMaterials/SkaraHD"
    lab.PACK.mkdir(parents=True, exist_ok=True)
    for folder in ["HDAnimations", "WorldModels"]:
        (lab.APP / "Data" / folder).mkdir(exist_ok=True)
    for name in ["TazUO.dll", "ClassicUO.Renderer.dll"]:
        shutil.copyfile(lab.LAB / "p48art-bin" / name, lab.APP / name)
    # Fixed visual probe uses two times per pose. Move player off the object.
    lab.POSES = [
        (x + 2, y + 2, 0) for x, y, _, _ in (r["sample"]["xyzHue"] for r in items)
    ]
    lab.POSES[0] = (3009, 1108, 0)
    lab.POSES[7] = (3030, 1044, 0)
    lab.POSES[8] = (2973, 1016, 0)
    out = g.ensure_art_dir(ROOT / "scenes")
    for tag in steps:
        if tag == "mark":
            lab.mark()
            continue
        if tag not in ("live", "base", "black", "white"):
            raise ValueError(tag)
        try:
            lab.install(tag)
            for i, (x, y, _) in enumerate(lab.POSES):
                if os.getenv("RECAPTURE") and str(i) not in os.environ[
                    "RECAPTURE"
                ].split(","):
                    continue
                key = f"{tag}-{i}"
                label = f"p53-{key}-{uuid.uuid4().hex[:6]}"
                cache = lab.LAB / ("cache-" + label)
                cache.mkdir()
                env = dict(
                    os.environ,
                    P3_BIN="p53art",
                    P3_FIXED="1",
                    P3_FAR="0",
                    QA_X=str(x),
                    QA_Y=str(y),
                    TAZUO_HD_CACHE=str(cache),
                )
                subprocess.run(
                    [
                        "python3",
                        "-B",
                        str(lab.LAB / "run.py"),
                        f"{label}:240,0,0,60,2304,960,70,0",
                    ],
                    env=env,
                    check=True,
                )
                d = lab.LAB / label
                assert "bad=0" in (d / "scene.txt").read_text()
                for frame, minute, name in [(99, 720, tag), (129, 0, "night")]:
                    if minute == 0 and tag != "live":
                        continue
                    path = d / f"{frame}-{x}-{y}-{minute}-composite-2304x960.rgba.gz"
                    im = Image.frombytes(
                        "RGBA", (2304, 960), gzip.decompress(path.read_bytes())
                    ).convert("RGB")
                    im.save(out / f"{name}-{i}.png", compress_level=1)
                g.write(
                    out / f"{key}.json",
                    {
                        "run": label,
                        "graphic": items[i]["id"],
                        "pose": [x, y],
                        "client": g.sha((lab.APP / "TazUO.dll").read_bytes()),
                        "renderer": g.sha(
                            (lab.APP / "ClassicUO.Renderer.dll").read_bytes()
                        ),
                    },
                )
        finally:
            lab.install("live")
    for item in items:
        for f, digest in item["sha256"].items():
            assert g.sha((lab.PACK / f).read_bytes()) == digest


if __name__ == "__main__":
    if sys.argv[1] in ("pilot", "test"):
        boards(sys.argv[1])
    else:
        capture(sys.argv[1:])
