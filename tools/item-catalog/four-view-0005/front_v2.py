#!/usr/bin/env python3
"""Create a dimensioned front master from the corrected 0x0005 shape brief."""
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "art/item/0005-front-v2"
SOURCE = ROOT / "art/item/0005-hd-first-v1/source-reference.png"
CANVAS = (-600, -54, 600, 1570)
SCALE = 3
RESOLUTION = 900

OUTER = {"cx": 0, "cy": 1176, "rx": 270, "ry": 336}
INNER = {"cx": 0, "cy": 1192, "rx": 157, "ry": 235}

# Coordinates are millimetres, with zero at the foot and the mating edge on X=0.
# Each sequence describes only the right-hand outline. Reflection supplies the full silhouette.
BEAM_UPPER = (
    (0, 865), (160, 865), (288, 864), (389, 869), (448, 889), (490, 911), (506, 909),
    (516, 901), (520, 890),
)
BEAM_LOWER = (
    (520, 713), (510, 699), (494, 694), (457, 712), (412, 732), (371, 739), (285, 744),
    (187, 744), (0, 744),
)
STEM_SIDE = (
    (0, 914), (106, 914), (94, 864), (86, 821), (86, 746), (87, 654), (88, 484),
    (94, 315), (104, 214), (120, 126), (134, 67), (138, 40), (134, 20), (116, 0), (0, 0),
)


def full_polygon(points, *, stem=False):
    mirrored = tuple((-x, y) for x, y in reversed(points))
    if stem:
        return points + mirrored[1:-1]
    return points + mirrored


def xy(point):
    x, y = point
    return (round((x - CANVAS[0]) * SCALE), round((CANVAS[3] - y) * SCALE))


def ellipse(draw, params, color):
    cx, cy, rx, ry = (params[k] for k in ("cx", "cy", "rx", "ry"))
    draw.ellipse([xy((cx - rx, cy + ry)), xy((cx + rx, cy - ry))], fill=color)


def geometry():
    width = (CANVAS[2] - CANVAS[0]) * SCALE
    height = (CANVAS[3] - CANVAS[1]) * SCALE
    mask = Image.new("L", (width, height))
    draw = ImageDraw.Draw(mask)
    ellipse(draw, OUTER, 255)
    draw.polygon([xy(p) for p in full_polygon(BEAM_UPPER + BEAM_LOWER)], fill=255)
    draw.polygon([xy(p) for p in full_polygon(STEM_SIDE, stem=True)], fill=255)
    ellipse(draw, INNER, 0)
    return mask


def styled(mask):
    ratio = RESOLUTION / mask.height
    size = 2 * round(mask.width * ratio / 2), RESOLUTION
    alpha = np.array(mask.resize(size, Image.Resampling.LANCZOS))
    inside = np.uint8(alpha >= 128)
    relief = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
    yy, xx = np.ogrid[:size[1], :size[0]]
    x = (xx + .5) / size[0]
    y = (yy + .5) / size[1]
    # A narrow bevel keeps the stone reading while preserving a clearly traceable edge.
    edge = np.exp(-((relief - 2.2) / 2.7) ** 2)
    grain = np.sin(91 * x + 20 * np.sin(17 * y)) * np.sin(117 * y + 9 * x)
    grain += .35 * np.cos(313 * x - 291 * y)
    glow = .16 * (1 - y) + .07 * (1 - x) + .14 * edge + .012 * grain
    rgb = np.clip(np.array([.45, .45, .415]) + glow[..., None], 0, 1)
    rgba = np.dstack((np.uint8(rgb * 255 + .5), alpha))
    rgba[alpha == 0, :3] = 0
    return Image.fromarray(rgba)


def write_svg(path, half=False):
    left = 0 if half else -600
    right = 600
    top = CANVAS[3]
    height = CANVAS[3] - CANVAS[1]

    def points(values):
        return " ".join(f"{x},{y}" for x, y in values)

    text = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left} {-top} {right-left} {height}">
  <title>0x0005 orthographic front {"half" if half else "assembly"}</title>
  <defs>
    <mask id="shape" maskUnits="userSpaceOnUse" x="-610" y="-1600" width="1220" height="1670">
      <g transform="scale(1,-1)" fill="white">
        <ellipse cx="0" cy="1176" rx="270" ry="336"/>
        <polygon points="{points(full_polygon(BEAM_UPPER + BEAM_LOWER))}"/>
        <polygon points="{points(full_polygon(STEM_SIDE, stem=True))}"/>
        <ellipse cx="0" cy="1192" rx="157" ry="235" fill="black"/>
      </g>
    </mask>
  </defs>
  <rect x="-600" y="-1570" width="1200" height="{height}" fill="#999789" mask="url(#shape)"/>
</svg>
"""
    path.write_text(text, encoding="utf-8")


def width_at(binary, y):
    row = round((CANVAS[3] - y) * SCALE)
    return int(binary[row].sum()) / SCALE


def height_at(binary, x):
    column = round((x - CANVAS[0]) * SCALE)
    top, bottom = [round((CANVAS[3] - y) * SCALE) for y in (995, 658)]
    return int(binary[top:bottom, column].sum()) / SCALE


def verify(mask):
    binary = np.uint8(np.asarray(mask) >= 128)
    down = cv2.resize(binary, (333, 450), interpolation=cv2.INTER_NEAREST)
    contours, h = cv2.findContours(down, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    external = sum(cv2.contourArea(c) > 1 and h[0, i, 3] == -1 for i, c in enumerate(contours))
    holes = sum(cv2.contourArea(c) > 1 and h[0, i, 3] >= 0 for i, c in enumerate(contours))
    stem_shaft, stem_foot = width_at(binary, 460), width_at(binary, 54)
    arm_body, arm_tip = height_at(binary, 295), height_at(binary, 489)
    assert external == 1 and holes == 1, (external, holes)
    assert arm_tip > arm_body * 1.5
    assert stem_foot > stem_shaft * 1.4
    assert OUTER["ry"] > OUTER["rx"] and INNER["ry"] > INNER["rx"]
    return {"closedOuterComponents": int(external), "throughHoles": int(holes),
            "ellipseOuterWidthHeightMm": [OUTER["rx"] * 2, OUTER["ry"] * 2],
            "crossbarBodyHeightMm": round(arm_body, 1), "crossbarEndHeightMm": round(arm_tip, 1),
            "stemShaftWidthMm": round(stem_shaft, 1), "stemFootWidthMm": round(stem_foot, 1)}


def draw_review(front, half):
    board = Image.new("RGB", (1150, 700), "#26332f")
    draw = ImageDraw.Draw(board)
    title = ImageFont.load_default(size=26)
    caption = ImageFont.load_default(size=15)
    source = Image.open(SOURCE).convert("RGBA")
    raw = source.crop(source.getbbox())
    raw = raw.resize((round(raw.width * 460 / raw.height), 460), Image.Resampling.NEAREST)
    # All three use the same display height, with widths left as authored.
    for x, header, note, image in [
        (188, "Oblique source", "Half piece / unrectified", raw),
        (580, "Front elevation", "Assembled shape", front),
        (949, "0x0005 front half", "Mating edge at X = 0", half),
    ]:
        draw.rounded_rectangle((x - 170, 28, x + 170, 666), radius=9, fill="#1b2623", outline="#53645a", width=1)
        draw.text((x, 66), header, fill="#f3e7cb", font=title, anchor="mt")
        draw.text((x, 112), note, fill="#c4cdc1", font=caption, anchor="mt")
        image = image.crop(image.getbbox())
        image = image.resize((round(image.width * 460 / image.height), 460),
                             Image.Resampling.NEAREST if header == "Oblique source" else Image.Resampling.LANCZOS)
        board.paste(image, (round(x - image.width / 2), 155), image)
    board.save(OUT / "front-review.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mask = geometry()
    metrics = verify(mask)
    image = styled(mask)
    half = image.crop((image.width // 2, 0, image.width, image.height))
    image.save(OUT / "front-full.png")
    half.save(OUT / "front-0005.png")
    write_svg(OUT / "front-full.svg")
    write_svg(OUT / "front-0005.svg", half=True)
    draw_review(image, half)
    note = {"graphic": "0005", "version": "front-v2", "status": "front-only-study",
            "source": SOURCE.relative_to(ROOT).as_posix(), "sourceSha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "intendedHeightM": 1.512, "halfSpanM": .52, "frontPlane": "X/Y", "matingLineX": 0,
            "metrics": metrics, "design": {"outerEllipse": OUTER, "innerEllipse": INNER,
                                            "beamUpper": BEAM_UPPER, "beamLower": BEAM_LOWER, "stemSide": STEM_SIDE}}
    (OUT / "front-spec.json").write_text(json.dumps(note, indent=2) + "\n")
    print(json.dumps(metrics))


if __name__ == "__main__":
    main()
