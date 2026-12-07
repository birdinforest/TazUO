#!/usr/bin/env python3
"""Draw calibrated orthographic construction inputs before creating the Three.js model."""
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "art/item/0005-four-view-v1"
SOURCE = ROOT / "art/item/0005-hd-first-v1/source-reference.png"
VIEWS = OUTPUT / "views"

SPAN = .52
HEIGHT = 1.512
Z_LIMIT = .155
MASK_SIZE = 640

# Model-space coordinates in metres. The front is a custom rectified half-ankh study.
FRONT = [
    (0, 0), (.112, 0), (.154, .082), (.135, .205), (.133, .685),
    (.256, .723), (.408, .760), (.506, .802), (.52, .853), (.461, .906),
    (.395, .886), (.246, .836), (.163, .806), (.119, .866), (.164, .931),
    (.239, 1.013), (.306, 1.107), (.333, 1.21), (.324, 1.323), (.271, 1.406),
    (.170, 1.48), (.072, 1.512), (0, 1.512), (0, 1.337), (.066, 1.337),
    (.125, 1.320), (.164, 1.276), (.178, 1.22), (.155, 1.153), (.108, 1.087),
    (.061, 1.047), (0, 1.008),
]

# Front and rear side offsets are independently inferred, in order from sole to crown.
SECTIONS = [
    (0, -.090, .094), (.073, -.119, .113), (.16, -.108, .112), (.24, -.085, .089),
    (.61, -.086, .105), (.715, -.110, .122), (.825, -.126, .135), (.94, -.103, .108),
    (1.06, -.094, .094), (1.20, -.107, .103), (1.35, -.098, .119),
    (1.45, -.087, .113), (1.512, -.069, .083),
]

PLAN = [(0, -.116), (.12, -.122), (.26, -.116), (.42, -.103), (.52, -.080),
        (.52, .106), (.465, .128), (.32, .134), (.15, .133), (0, .124)]
CROWN = [(0, -.064), (.081, -.068), (.138, -.050), (.145, .045), (.079, .082), (0, .080)]
SOLE = [(0, -.087), (.083, -.090), (.125, -.075), (.130, .066), (.086, .094), (0, .093)]

DOMAINS = {
    "front": [[-.012, .54], [-.016, 1.53]],
    "side": [[-Z_LIMIT, Z_LIMIT], [-.016, 1.53]],
    "top": [[-.012, .54], [-Z_LIMIT, Z_LIMIT]],
    "bottom": [[-.012, .54], [-Z_LIMIT, Z_LIMIT]],
}


def coordinates(points, domain, width, height, margin=0):
    (umin, umax), (vmin, vmax) = domain
    return [(round(margin + (u - umin) / (umax - umin) * (width - 2 * margin - 1)),
             round(margin + (vmax - v) / (vmax - vmin) * (height - 2 * margin - 1))) for u, v in points]


def draw_mask(points, domain, path):
    mask = np.zeros((MASK_SIZE, MASK_SIZE), np.uint8)
    shape = np.array(coordinates(points, domain, MASK_SIZE, MASK_SIZE), np.int32)
    cv2.fillPoly(mask, [shape], 255)
    Image.fromarray(mask).save(path)


def make_view(key, outline, detail, title, subtitle, reverse=False):
    # Four rendered images serve as readable projections. The corresponding binary sheets drive meshing.
    canvas = Image.new("RGB", (610, 490), "#172322")
    d = ImageDraw.Draw(canvas)
    normal = ImageFont.load_default(size=16)
    large = ImageFont.load_default(size=27)
    d.text((28, 22), title, fill="#f3e4c1", font=large)
    d.text((29, 60), subtitle, fill="#b7c6bd", font=normal)
    box = (60, 104, 550, 434)
    horizontal, vertical = DOMAINS[key]
    scale = min((box[2] - box[0]) / (horizontal[1] - horizontal[0]),
                (box[3] - box[1]) / (vertical[1] - vertical[0]))
    cu, cv = sum(horizontal) / 2, sum(vertical) / 2

    def points(poly):
        return [(305 + (u - cu) * scale, 267 - (-1 if reverse else 1) * (v - cv) * scale) for u, v in poly]

    for i in range(-7, 8):
        a = 305 + i * .1 * scale
        b = 267 + i * .1 * scale
        if box[0] <= a <= box[2]:
            d.line((a, box[1], a, box[3]), fill="#30423d")
        if box[1] <= b <= box[3]:
            d.line((box[0], b, box[2], b), fill="#30423d")
    d.polygon(points(outline), fill="#6d7567", outline="#ded5bc", width=2)
    if key == "front":
        for u, v in [(.104, .18), (.103, .58), (.305, .781), (.226, 1.22), (.125, 1.425)]:
            p, q = points([(u - .021, v - .006), (u + .018, v + .006)])
            d.line((p, q), fill="#cbb998", width=2)
        d.line(points([(.018, .759), (.104, .772), (.181, .767)]), fill="#bb9152", width=4)
    elif key == "side":
        d.line(points([(0, 0), (0, HEIGHT)]), fill="#b7a988", width=2)
        for y, back, front in SECTIONS[::2]:
            p, q = points([(back, y), (front, y)])
            d.line((p, q), fill="#b7a988", width=1)
    elif detail:
        d.polygon(points(detail), fill="#ac8852", outline="#ead6aa", width=2)
    scale_origin = (32, 454)
    d.line((scale_origin, (32 + scale * .1, 454)), fill="#e4d8bb", width=3)
    d.text((40 + scale * .1, 444), "0.10 m", fill="#b7c6bd", font=normal)
    canvas.save(VIEWS / f"{key}.png")
    return canvas


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    VIEWS.mkdir(parents=True, exist_ok=True)
    side = [(back, y) for y, back, _ in SECTIONS] + [(front, y) for y, _, front in reversed(SECTIONS)]
    plots = [("front", FRONT, None, "FRONT", "X / Y  ·  rectified outline and mating edge"),
             ("side", side, None, "SIDE", "Z / Y  ·  thickness varies by height"),
             ("top", PLAN, CROWN, "TOP", "X / Z  ·  crown contact in brass"),
             ("bottom", PLAN, SOLE, "BOTTOM", "X / Z, underside  ·  bearing area in brass")]
    sheet = Image.new("RGB", (1246, 1006), "#101b1a")
    for i, (tag, outline, inset, title, subtitle) in enumerate(plots):
        draw_mask(outline, DOMAINS[tag], VIEWS / f"{tag}-mask.png")
        if inset:
            draw_mask(inset, DOMAINS[tag], VIEWS / f"{tag}-contact.png")
        sheet.paste(make_view(tag, outline, inset, title, subtitle, reverse=tag == "bottom"),
                    (8 + (i % 2) * 618, 8 + (i // 2) * 498))
    sheet.save(OUTPUT / "four-views.png")
    source = Image.open(SOURCE).convert("RGBA")
    evidence = {
        "graphic": "0005", "assetVersion": "0005-four-view-v1", "state": "orthographic-inputs",
        "source": {"file": SOURCE.relative_to(ROOT).as_posix(), "sha256": digest(SOURCE), "canvas": list(source.size),
                   "visibleBox": list(source.getchannel("A").getbbox()), "tileHeightZ": 12},
        "projectionAnalysis": {"type": "single oblique static sprite", "observed": [
            "straight mating edge and half ring", "descending diagonal arm in screen space",
            "dark exposed edge next to the light outer face"],
            "rectification": "remove the projected diagonal from the construction axes; do not treat the sprite outline as a front elevation",
            "estimated": ["out-of-plane depth", "back surface", "crown and sole contact faces"]},
        "dimensionsM": {"spanX": SPAN, "heightY": HEIGHT, "nominalDeepZ": .26, "seamX": 0.0},
        "axes": {"right": "X from mating plane toward arm", "up": "Y", "depth": "Z"},
        "domains": DOMAINS, "masks": {p.name: digest(p) for p in sorted(VIEWS.glob("*-*.png"))},
    }
    (OUTPUT / "orthographic.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
    print(f"Saved four orthographic master drawings and {len(evidence['masks'])} checked input masks")


if __name__ == "__main__":
    main()
