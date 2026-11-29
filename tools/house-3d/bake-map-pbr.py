"""Bake higher-resolution PBR data while retaining the Skara map palette."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent / 'assets' / 'map-building'
SOURCE = ROOT / 'style'
TARGET = ROOT / 'pbr'
SIZE = (768, 1152)

# The scale of the additional details follows the material, not the source pixel grid.
MATERIALS = {
    'plaster': ('mineral', .89, .48),
    'oak': ('grain', .69, .96),
    'floor': ('grain', .72, .87),
    'stone': ('mineral', .81, .98),
    'quoin': ('mineral', .85, .84),
    'stair': ('mineral', .77, 1.02),
    'stair-hue': ('mineral', .77, 1.02),
    'south': ('grain', .85, 1.08),
    'north': ('grain', .85, 1.08),
    'glass': ('glass', .19, .35),
}


def noise(rng, columns, rows):
    grid = rng.integers(0, 256, (rows, columns), dtype=np.uint8)
    image = Image.fromarray(grid).resize(SIZE, Image.Resampling.BICUBIC)
    return np.asarray(image, dtype=np.float32) / 127.5 - 1


def map_image(name, role):
    with Image.open(SOURCE / f'{name}-{role}.png') as image:
        return np.asarray(image.convert('RGB').resize(SIZE, Image.Resampling.LANCZOS), dtype=np.float32)


def write(name, role, rgb):
    pixels = np.uint8(np.clip(rgb + .5, 0, 255))
    Image.fromarray(pixels).save(TARGET / f'{name}-{role}.png', optimize=True)


def tile_edges(data, overlap, axes=(0, 1)):
    data = data.copy()
    for axis in axes:
        rows = np.swapaxes(data, 0, axis)
        mix = np.linspace(.5, 0, overlap).reshape((-1,) + (1,) * (rows.ndim - 1))
        delta = rows[-overlap:][::-1] - rows[:overlap]
        rows[:overlap] += delta * mix
        rows[-overlap:] -= (delta * mix)[::-1]
    return data


def fine_pigment(original, name):
    # The old source contains soft lighting mottles. Retain its color range while
    # letting the new surface and live light supply material-scale detail.
    blurred = Image.fromarray(np.uint8(original)).filter(ImageFilter.GaussianBlur(38))
    broad = np.asarray(blurred, dtype=np.float32)
    mean = original.mean(axis=(0, 1))
    retention = .23 if name == 'plaster' else .40
    return mean + (broad - mean) * retention + (original - broad) * .66


def bake(name, kind, roughness, strength, rng):
    original = map_image(name, 'color')
    shingle = name in ('north', 'south')
    tiled = name != 'glass'
    tile_axes = (1,) if shingle else (0, 1)
    if kind == 'grain':
        fibre = noise(rng, 225, 23)
        split = noise(rng, 104, 41)
        scratches = noise(rng, 370, 26)
        rows, cols = np.indices(fibre.shape)
        bend = np.rint(3 * np.sin(rows * .017) + 2 * np.sin(rows * .043 + cols * .015)).astype(int)
        fibre = fibre[rows, (cols + bend) % SIZE[0]]
        pits = np.maximum(-fibre * .66 + split * .44 - .47, 0)
        height = fibre * .21 + split * .14 - pits * .61 + scratches * .081
        if shingle:
            # A few readable splits per board survive mid-range mip filtering.
            lengths = noise(rng, 29, 9)
            shallow_splits = np.maximum(-lengths - .15, 0) ** 1.5
            height += lengths * .09 - shallow_splits * .21
    elif kind == 'mineral':
        grains = noise(rng, 157, 225)
        chips = noise(rng, 68, 101)
        pores = noise(rng, 333, 500)
        pits = np.maximum(-grains * .48 - pores * .62 - .50, 0)
        height = grains * .17 + chips * .16 - pits * .63 + pores * .072
    else:
        ripple = noise(rng, 27, 44) + noise(rng, 58, 18) * .24
        pits = np.zeros_like(ripple)
        height = ripple * .10

    # Keep the inherited pigment and larger marks, including shingle lips and glass glints.
    if tiled:
        height = tile_edges(height, 20, tile_axes)
        pits = tile_edges(pits, 20, tile_axes)
        original = fine_pigment(original, name)
    detail_gain = 66 if shingle else 9 if kind == 'glass' else 34
    color_detail = (height - height.mean()) * detail_gain
    if shingle:
        v = np.linspace(0, 1, SIZE[1])[:, None]
        worn_edge = 18 * np.exp(-((v - .93) / .049) ** 2) - 22 * np.exp(-((v - 1) / .043) ** 2)
        color_detail += worn_edge - worn_edge.mean()
    color = original + color_detail[..., None]
    write(name, 'color', tile_edges(color, 26, tile_axes) if tiled else color)

    # Combine the old broad relief with new material-scale slopes in tangent space.
    xy = np.zeros((*height.shape, 2), dtype=np.float32)
    if kind != 'glass':
        broad_strength = .17 if name == 'plaster' else .30
        xy = (map_image(name, 'normal')[..., :2] / 127.5 - 1) * broad_strength
    dy, dx = np.gradient(height)
    xy += np.stack((-dx, dy), axis=-1) * strength * (1.3 if kind == 'glass' else 1.76)
    if tiled:
        xy = tile_edges(xy, 16, tile_axes)
    normal = np.dstack((xy, np.ones_like(height)))
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    write(name, 'normal', (normal * .5 + .5) * 255)

    smooth = noise(rng, 31, 38)
    rough_signal = roughness + smooth * (.055 if kind == 'glass' else .075) - height * .05
    channels = np.stack((1 - np.minimum(pits * .23, .18),
                         np.clip(rough_signal, .10, .99), np.zeros_like(height)), axis=-1)
    write(name, 'orm', (tile_edges(channels, 20, tile_axes) if tiled else channels) * 255)


if __name__ == '__main__':
    TARGET.mkdir(exist_ok=True)
    random = np.random.default_rng(6923)
    for name, values in MATERIALS.items():
        bake(name, *values, random)
    print(f'{len(MATERIALS)} PBR materials, {SIZE[0]}×{SIZE[1]} each')
