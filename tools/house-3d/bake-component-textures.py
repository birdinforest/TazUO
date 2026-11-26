"""Build UV material maps for the solid component kit from Skara sprite samples."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ASSETS = Path(__file__).resolve().parent / 'assets'
OUT = ASSETS / 'components'
FACES = {
    # Crop rectangles in the rectified maps from bake-textures.py.
    'plaster': ('post', (5, 51, 53, 248), (512, 512), (191, 172, 140), (1, 1), .86, 1.3),
    'oak': ('wood', (16, 12, 106, 111), (384, 768), (111, 75, 48), (1, 5), .79, 1.7),
    'floor': ('wood', (13, 12, 116, 115), (384, 768), (157, 117, 78), (2, 9), .76, 1.3),
    'stone': ('stone', (4, 17, 71, 107), (512, 512), (122, 118, 101), (1, 1), .90, 2.2),
    'south': ('roof-south', (48, 48, 74, 84), (384, 512), (147, 101, 68), (1, 4), .80, 1.8),
    'north': ('roof-north', (44, 54, 74, 87), (384, 512), (143, 98, 66), (1, 4), .80, 1.8),
    'glass': ('window', (13, 118, 23, 143), (384, 384), (99, 137, 142), (2, 3), .27, .25),
    'iron': (None, None, (384, 384), (78, 68, 55), (1, 1), .49, 1.5),
}


def noise(rng, width, height, columns, rows):
    seed = rng.integers(0, 256, (rows, columns), dtype=np.uint8)
    image = Image.fromarray(seed).resize((width, height), Image.Resampling.BICUBIC)
    return np.asarray(image, dtype=np.float32) / 127.5 - 1


def png(data, path):
    Image.fromarray(np.uint8(np.clip(data + .5, 0, 255))).save(path, optimize=True)


def bake(name, recipe, rng):
    source, crop, (width, height), tint, (grain_x, grain_y), roughness, strength = recipe
    if source:
        patch = Image.open(ASSETS / f'{source}-color.png').crop(crop)
        # Extract broad pigment without carrying joints and sprite edge shadows.
        pigment = patch.resize((width, height), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(19))
        value = np.asarray(pigment, dtype=np.float32) @ np.array([.2126, .7152, .0722])
        pigment = np.clip((value - value.mean()) * .16, -13, 13)
    else:
        pigment = np.zeros((height, width), dtype=np.float32)
    field = noise(rng, width, height, 15, 13)
    fibre = noise(rng, width, height, 128 // grain_x, max(3, 128 // (grain_y * 3)))
    detail = noise(rng, width, height, width // 2, height // 2)
    pits = np.maximum(detail * .8 + fibre * .35 - .58, 0)
    height_map = field * .055 + fibre * .14 + detail * .03 - pits * .16
    if name in ('oak', 'floor', 'south', 'north'):
        vertical = noise(rng, width, height, 94, 6)
        height_map += vertical * .16
    if name == 'stone':
        height_map += noise(rng, width, height, 35, 28) * .17
    color = np.asarray(tint)[None, None, :] + (pigment + height_map * 58 + field * 7)[..., None]
    dy, dx = np.gradient(height_map)
    normal = np.stack((-dx * strength, dy * strength, np.ones_like(height_map)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    packed = np.stack((255 - pits * 100, (roughness + fibre * .06) * 255,
                       np.full_like(pits, 220 if name == 'iron' else 0)), axis=-1)
    png(color, OUT / f'{name}-color.png')
    png((normal * .5 + .5) * 255, OUT / f'{name}-normal.png')
    png(packed, OUT / f'{name}-orm.png')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    rng = np.random.default_rng(488291)
    for name, recipe in FACES.items():
        bake(name, recipe, rng)
