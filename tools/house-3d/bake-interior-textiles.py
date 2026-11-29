"""Draw original woven designs and small framed landscapes for the Skara interior."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / 'assets' / 'map-building' / 'interior'
SIZE = (768, 1152)


def carpet(name, ground, border, trim, ornament, seed):
    width, height = SIZE
    rng = np.random.default_rng(seed)
    blue = name.startswith('blue')
    image = Image.new('RGB', SIZE, border)
    draw = ImageDraw.Draw(image)
    inset = 57 if blue else 79
    draw.rectangle((inset, inset, width - inset - 1, height - inset - 1), fill=ground)
    for edge, color, line in (
        (4, '#223549' if blue else '#53221b', 4),
        (inset - 13, trim, 3), (inset - 4, '#172739' if blue else '#60291e', 4),
        (inset + 6, trim, 2),
    ):
        draw.rectangle((edge, edge, width - edge - 1, height - edge - 1), outline=color, width=line)

    if blue:
        # Four loose groupings of petal knots leave open space between the sprays.
        for cx, cy in [(248, 213), (481, 462), (267, 689), (383, 927)]:
            for dx, dy in [(0, 0), (-59, -55), (57, -53), (-53, 60), (56, 58)]:
                x, y = cx + dx, cy + dy
                for px, py in [(-8, -7), (8, -7), (-8, 7), (8, 7)]:
                    draw.polygon([(x + px - 6, y + py), (x + px, y + py - 6),
                                  (x + px + 6, y + py), (x + px, y + py + 6)], fill=ornament)
                draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=trim)
        for x in range(15, width - 10, 14):
            for y, sign in [(9, 1), (height - 10, -1)]:
                draw.line((x, y, x - 5, y + sign * 13, x + 4, y + sign * 27), fill='#486077', width=5)
        for y in range(15, height - 10, 14):
            for x, sign in [(9, 1), (width - 10, -1)]:
                draw.line((x, y, x + sign * 13, y - 5, x + sign * 27, y + 4), fill='#486077', width=5)
    else:
        for row, y in enumerate(range(132, height - 107, 104)):
            for x in range(135 + (row % 2) * 22, width - 104, 99):
                draw.line((x - 9, y - 8, x + 1, y - 3, x - 5, y + 8), fill=ornament, width=4)
                draw.line((x + 9, y - 8, x - 1, y - 3, x + 5, y + 8), fill=ornament, width=4)
                draw.point((x, y), fill=trim)
        for x in (width // 3, width * 2 // 3):
            for y in range(12, height - 12, 12):
                draw.line((x, y, x, y + 3), fill='#895143', width=1)
        for y in range(height // 5, height, height // 5):
            for x in range(10, width - 12, 12):
                draw.line((x, y, x + 3, y), fill='#895143', width=1)

    y, x = np.mgrid[:height, :width]
    yarn = np.cos(x * np.pi * .35 + y * np.pi * .32)
    cross = np.cos(x * np.pi * .34 - y * np.pi * .31)
    weave = .54 * yarn + .34 * cross + .30 * yarn * cross
    twill = np.cos(y * np.pi * .14) * np.cos(x * np.pi * .16)
    patch = np.asarray(Image.fromarray(rng.uniform(-1, 1, (24, 17)).astype('float32')).resize(
        SIZE, Image.Resampling.BICUBIC))
    fibers = rng.normal(0, 1.25, SIZE[::-1])
    rgb = np.asarray(image, dtype=np.float32) + (weave * 10 + twill * 4.5 + patch * 3 + fibers)[..., None]
    Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(OUT / f'{name}.webp', quality=94)
    dy, dx = np.gradient(weave * .72 + twill * .39 + patch * .23)
    normal = np.stack((-dx, dy, np.ones_like(dx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    colors = np.stack((1 - np.maximum(-weave, 0) * .18, .92 + .039 * weave, np.zeros_like(weave)), axis=-1)
    for role, values in [('normal', normal * .5 + .5), ('orm', colors)]:
        encoded = np.clip(np.rint(values * 85) * 3, 0, 255).astype('uint8')
        Image.fromarray(encoded).save(OUT / f'{name}-{role}.webp', lossless=True)


def landscape(name, sky, far, near, water):
    width, height = 224, 288
    image = Image.new('RGB', (width, height), sky)
    draw = ImageDraw.Draw(image)
    draw.ellipse((135, 39, 166, 70), fill='#e6bc78')
    draw.polygon([(0, 174), (59, 105), (93, 139), (151, 98), (224, 152), (224, 288), (0, 288)], fill=far)
    draw.polygon([(0, 195), (42, 165), (86, 191), (132, 144), (224, 159), (224, 288), (0, 288)], fill=near)
    draw.polygon([(125, 170), (156, 175), (119, 211), (172, 245), (196, 288), (62, 288),
                  (104, 233), (84, 210)], fill=water)
    rng = np.random.default_rng(14)
    rgb = np.asarray(image, dtype=np.float32) + rng.normal(0, 3, (height, width, 1))
    Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(OUT / f'{name}.webp', quality=91)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    carpet('blue-rug', '#212b43', '#253f59', '#92815f', '#82705a', 56)
    carpet('red-rug', '#69231e', '#883627', '#ad6f44', '#a87149', 45)
    landscape('woodland', '#52684f', '#9c9259', '#344333', '#ac9460')
    landscape('river', '#8a6042', '#57464a', '#3d3d36', '#574d55')
