"""Rectify building sprite faces into opaque UV textures for the Three.js model."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
HD = HERE.parents[1] / 'src/ClassicUO.Client/Data/WorldMaterials/SkaraHD'
OUT = HERE / 'assets'

# Coordinates in the original pixel grid, clockwise from the UV top left.
# Roof +Z and -Z both run from ridge (top in UV) to eave.
WALL = ((1, 8), (20, 27), (20, 102), (1, 83))
FACES = {
    'post': ('0133', WALL, (80, 300)),
    'brace-left': ('0130', WALL, (80, 300)),
    'brace-right': ('012E', WALL, (80, 300)),
    'window': ('0156', WALL, (80, 300)),
    'roof-south': ('05CF', ((22, 4), (43, 24), (24, 54), (3, 34)), (96, 144)),
    'roof-north': ('05D0', ((3, 9), (25, 32), (44, 22), (22, 2)), (96, 144)),
    'stone': ('001F', ((17, 39), (36, 20), (36, 50), (17, 69)), (80, 124)),
    'wood': ('0720', ((4, 22), (22, 4), (40, 22), (22, 40)), (128, 128)),
}
ROOF_COLORS = {'roof-south': (125, 85, 60), 'roof-north': (125, 85, 60)}


def sample_face(image, corners, size):
    # Pillow samples the quad in UL, LL, LR, UR order in source pixel edges.
    quad = tuple(v * 4 for index in (0, 3, 2, 1) for v in corners[index])
    return image.transform(size, Image.Transform.QUAD, quad, Image.Resampling.BICUBIC)


def periodic(image, overlap=10):
    """Blend opposing edges in a narrow strip and preserve the interior detail."""
    data = np.asarray(image, dtype=np.float32)
    for axis in (0, 1):
        rows = np.swapaxes(data, axis, 0)
        weight = np.linspace(.5, 0, overlap).reshape((-1,) + (1,) * (rows.ndim - 1))
        difference = rows[-overlap:][::-1] - rows[:overlap]
        rows[:overlap] += weight * difference
        rows[-overlap:] -= (weight * difference)[::-1]
    return Image.fromarray(np.uint8(np.clip(data + .5, 0, 255)))


def relief_normal(color, wraps, strength):
    # Recompute in UV space. The original slopes and screen-space axes are gone.
    height = np.asarray(color.convert('L'), dtype=np.float32) / 255
    coarse = np.asarray(color.convert('L').filter(ImageFilter.GaussianBlur(5)), dtype=np.float32) / 255
    height = height - coarse * .65
    if wraps:
        dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * .5
        dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * .5
    else:
        dy, dx = np.gradient(height)
    normal = np.stack((-dx * strength, dy * strength, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return Image.fromarray(np.uint8((normal * .5 + .5) * 255 + .5))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', type=Path, default=HERE.parents[2] / 'UO-Memento/art/skara-resource-catalog')
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    for name, (graphic, corners, size) in FACES.items():
        source = Image.open(args.catalog / 'png' / f'static-{graphic}.png').convert('RGBA')
        source.save(OUT / f'{graphic}-sprite.png')
        sprite = Image.open(HD / f'{graphic}-albedo.png').convert('RGBA')
        assert sprite.size == tuple(v * 4 for v in source.size), graphic
        sprite.save(OUT / f'{graphic}-hd.png')
        sampled = sample_face(sprite, corners, size)
        assert np.percentile(np.asarray(sampled)[..., 3], 2) >= 222, f'{graphic}: quad extends off the chosen face'
        # The mesh defines coverage, so the UV map only needs the sampled RGB.
        color = sampled.convert('RGB')
        wraps = name.startswith('roof') or name in ('stone', 'wood')
        if name in ROOF_COLORS:
            pixels = np.asarray(color, dtype=np.float32)
            target = np.asarray(ROOF_COLORS[name], dtype=np.float32)
            # Balance light and dark source orientations before lighting the 3D slopes.
            gain = np.clip(target / np.mean(pixels, axis=(0, 1)), .82, 1.30)
            color = Image.fromarray(np.uint8(np.clip(pixels * gain + .5, 0, 255)))
        if wraps:
            color = periodic(color)
        color.save(OUT / f'{name}-color.png', optimize=True)
        relief_normal(color, wraps, 3.1 if name.startswith('roof') else 2.0).save(
            OUT / f'{name}-normal.png', optimize=True)
        data_maps = []
        for role in ('ao', 'roughness'):
            data = sample_face(Image.open(HD / f'{graphic}-{role}.png').convert('L'), corners, size)
            data_maps.append(periodic(data) if wraps else data)
        ao, roughness = data_maps
        # Packed for both Three.js and glTF. Blue is metallic (zero for these materials).
        Image.merge('RGB', (ao, roughness, Image.new('L', size))).save(
            OUT / f'{name}-orm.png', optimize=True)
        print(f'{graphic} → {name} {size[0]}×{size[1]}')


if __name__ == '__main__':
    main()
