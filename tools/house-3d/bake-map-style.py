"""Transfer material details from the selected building's sprites to component UVs."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent / 'assets'
MAP = ROOT / 'map-building'
OUT = MAP / 'style'
SIZE = (256, 384)

# Quads are ordered upper left, upper right, lower right, lower left in UV space.
# Each crop contains a single material or shingle, with joins left to the mesh.
RECIPES = {
    'plaster': ('0203', ((2, 16), (19, 33), (19, 90), (2, 73)), (187, 169, 134), 1.05),
    'oak': ('post', ((63, 52), (73, 52), (73, 246), (63, 246)), (83, 53, 35), .73),
    'floor': ('04AB', ((15, 11), (19, 7), (35, 23), (31, 27)), (88, 61, 44), .66),
    'stone': ('0750', ((22, 3), (31, 12), (22, 21), (13, 12)), (131, 132, 114), .96),
    'stair': ('0752/0', ((4, 24), (23, 5), (27, 9), (8, 28)), (158, 154, 135), 1.08),
    'stair-hue': ('0752/2915', ((4, 24), (23, 5), (27, 9), (8, 28)), (98, 94, 87), 1.10),
    'quoin': ('0205', ((2, 36), (7, 41), (7, 64), (2, 59)), (155, 126, 89), .75),
    'south': ('roof-south', ((8, 57), (41, 57), (40, 108), (10, 106)), (125, 85, 62), .84),
    'north': ('roof-north', ((56, 52), (86, 55), (86, 105), (55, 103)), (113, 73, 48), .88),
    'glass': ('window', ((17, 115), (27, 115), (27, 145), (17, 145)), (140, 194, 204), .60),
}


def patch(source, corners, sprites, atlas):
    if source in ('post', 'roof-south', 'roof-north', 'window'):
        image = Image.open(ROOT / f'{source}-color.png').convert('RGBA')
    else:
        x, y, w, h = sprites[source if '/' in source else f'{source}/0']['rect']
        image = atlas.crop((x, y, x + w, y + h))
    quad = tuple(n for i in (0, 3, 2, 1) for n in corners[i])
    sampled = image.transform(SIZE, Image.Transform.QUAD, quad, Image.Resampling.BICUBIC)
    if sampled.getchannel('A').getextrema()[0] < 245:
        raise ValueError(f'{source} quad reaches transparent art')
    return np.asarray(sampled.convert('RGB'), dtype=np.float32)


def save(values, path):
    Image.fromarray(np.uint8(np.clip(values + .5, 0, 255))).save(path, optimize=True)


def bake(name, recipe, sprites, atlas):
    source, corners, base, gain = recipe
    sample = patch(source, corners, sprites, atlas)
    residual = sample - sample.mean(axis=(0, 1))
    y, x = np.mgrid[0:SIZE[1], 0:SIZE[0]]
    u = (x + .5) / SIZE[0]
    v = (y + .5) / SIZE[1]
    rgb = np.array(base) + residual * gain
    if name in ('south', 'north'):
        # The real shingle silhouette supplies the join. Keep a worn lip at the eave end.
        lip = np.exp(-((v - .93) / .036) ** 2)
        cleft = np.exp(-((v - .995) / .025) ** 2)
        rgb = rgb + (lip * 15 - cleft * 21)[..., None]
    if name == 'glass':
        glint = np.maximum(0, 1 - np.abs((u + .47 * v - .66) / .10))
        rgb = rgb + glint[..., None] * np.array([48, 34, 25])
    save(rgb, OUT / f'{name}-color.png')
    if name == 'glass':
        return
    luma = Image.fromarray(np.uint8(np.clip(sample @ [.2126, .7152, .0722], 0, 255)))
    smoothed = np.asarray(luma.filter(ImageFilter.GaussianBlur(2.2)), dtype=np.float32) / 255
    dy, dx = np.gradient(smoothed)
    normal = np.stack((-dx * 2.7, dy * 2.7, np.ones_like(dx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    save((normal * .5 + .5) * 255, OUT / f'{name}-normal.png')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    sprites = json.loads((MAP / 'building.json').read_text())['sprites']
    atlas = Image.open(MAP / 'sprites.png').convert('RGBA')
    for name, recipe in RECIPES.items():
        bake(name, recipe, sprites, atlas)
