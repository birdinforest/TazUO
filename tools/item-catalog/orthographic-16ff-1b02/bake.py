"""Bake PBR surfaces for the fountain, laboratory, and terrain Graphic batch."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'art/item/16ff-1b02-orthographic-v2/textures'
loader = spec_from_file_location('prior_surfaces', HERE.parent / 'orthographic-1270-16fe/bake.py')
prior = module_from_spec(loader)
loader.loader.exec_module(prior)
for recipe in (prior, prior.batch, prior.batch.base, prior.batch.base.library, prior.batch.base.library.previous):
    recipe.OUT = OUT

profiles = prior.profiles
profiles.update({
    'grass': ('foliage', .89, 0), 'snow': ('stone', .88, 0), 'mosaic': ('stone', .85, 0),
    'lavafall': ('stone', .41, 0), 'panel': ('timber', .78, 0), 'moon': ('stone', .88, 0),
    'beacon': ('glass', .29, 0), 'flame': ('glass', .24, 0), 'brass': ('metal', .51, .66),
})
LABELS = {
    0x196A: ('Snow', '#434952', '#ecefed'), 0x196B: ('Swamp', '#425039', '#bcc187'),
    0x196C: ('Water', '#2c4654', '#a7d4df'), 0x196D: ('Gate', '#4b4062', '#d2acf0'),
    0x196E: ('Gate', '#573c34', '#f0b578'), 0x196F: ('Detail', '#443b2b', '#d8c69e'),
    0x1970: ('Region', '#3b4130', '#d1cc9d'), 0x1971: ('Sea Chart', '#2e4246', '#bad0c7'),
    0x1972: ('World', '#3a4a41', '#d8c69e'), 0x1977: ('Dirt', '#524332', '#caa881'),
    0x1978: ('Furrows', '#4d3529', '#ceaa7d'), 0x1979: ('Lava', '#4c2b26', '#ff996a'),
}
profiles.update({f'label_{graphic:x}': ('terracotta', .83, 0) for graphic in LABELS})


def placard(graphic, size):
    name, background, ink = LABELS[graphic]
    image = Image.new('RGB', (512, 512), background)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=62)
    draw.rounded_rectangle((19, 19, 493, 493), radius=24, outline=ink, width=8)
    draw.rounded_rectangle((30, 30, 482, 482), radius=18, outline=ink, width=2)
    draw.text((256, 395), name, anchor='mm', font=font, fill=ink)
    for row in range(3):
        points = [(100 + col * 52, 145 + 58 * row + ((graphic + col * 23 + row * 10) % 33))
                  for col in range(7)]
        draw.line(points, fill=ink, width=12, joint='curve')
    return np.asarray(image.resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32) / 255


def colored_surface(name, size):
    if name.startswith('label_'):
        return placard(int(name[6:], 16), size)
    if name not in {'lavafall', 'moon', 'flame', 'beacon'}:
        return None

    coords = (np.arange(size) + .5) / size
    u, v = np.meshgrid(coords, coords)
    if name == 'lavafall':
        flow = u + .019 * np.sin(v * 13 + u * 8) + .009 * np.sin(v * 35 - u * 9)
        stripe = (np.sin(flow * 96) ** 2 * .37 + np.sin(flow * 37 + 1.1) ** 4 * .63)
        heat = np.clip(stripe * (.77 + .21 * np.cos(v * 7 + flow * 32) ** 2), 0, 1)
        return np.stack((.78 + .22 * heat, .53 + .47 * heat ** 1.3, .016 + .39 * heat ** 2.1), axis=2)
    if name == 'moon':
        value = np.full_like(u, .74)
        for x, y, radius in np.random.default_rng(113).uniform((0, 0, .011), (1, 1, .077), (24, 3)):
            distance = np.hypot(u - x, v - y) / radius
            value -= .20 * np.exp(-distance ** 2 * 2)
            value += .13 * np.exp(-((distance - .88) * 6) ** 2)
        return np.clip(value[..., None] * [.96, .98, 1], 0, 1)
    brightness = np.clip(1.15 - np.hypot((u - .5) * .8, (v - (.68 if name == 'flame' else .5)) * 1.4), 0, 1)
    return np.stack((.68 + .32 * brightness, .25 + .74 * brightness, .07 + .68 * brightness ** 1.6), axis=2)


def bake(job):
    prior.bake(job)
    name, lod, size = job
    pattern = colored_surface(name, size)
    if pattern is None:
        return
    for condition in ('new', 'aged'):
        file = OUT / lod / f'{name}-{condition}-albedo.png'
        with Image.open(file) as original:
            grain = np.asarray(original, dtype=np.float32) / 255
        strength = .72 if condition == 'new' else .60
        albedo = np.clip(pattern * (strength + .43 * grain), 0, 1)
        Image.fromarray(np.uint8(np.round(albedo * 255))).save(file, compress_level=4)


if __name__ == '__main__':
    import re

    items = json.loads((HERE / 'design.json').read_text())['items'].values()
    table = (HERE / 'model.mjs').read_text().split('const surfaces={')[1].split('};')[0]
    accents = set(re.findall(r"\['([\w]+)',", table))
    labels = {f'label_{item["phase"]:x}' for item in items if item['form'] == 'labels'}
    names = accents | labels | {item['skin'] for item in items} | {'banner_border'}
    missing = names - profiles.keys()
    if missing:
        raise ValueError(f'Undefined PBR atlases: {sorted(missing)}')
    jobs = [(name, lod, size) for name in sorted(names) for lod, size in (('high', 1024), ('low', 256))]
    with ProcessPoolExecutor(max_workers=5) as pool:
        list(pool.map(bake, jobs))
