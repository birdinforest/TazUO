"""Retint full-resolution CC0 surface scans for the Skara PBR preview."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'assets' / 'map-building'
SCAN_DATA = {
    # Color variants, normal slope scale, mean roughness and color contrast.
    'plaster': (['plaster'], .70, .84, .82),
    'oak': (['oak', 'floor'], 2.10, .72, 1.25),
    'stone': (['stone', 'stair', 'stair-hue'], .94, .63, 1.18),
    'quoin': (['quoin'], .61, .81, .79),
}
LUMA = np.array([.2126, .7152, .0722], dtype=np.float32)


def read_scan(cache, asset, role, record):
    slot = {'color': 'Diffuse.jpg', 'normal': 'nor_gl.png', 'orm': 'arm.png'}[role]
    path = cache / f'{asset}-{slot}'

    def matches(raw):
        return len(raw) == record['size'] and hashlib.md5(raw).hexdigest() == record['md5']

    if not path.exists() or not matches(path.read_bytes()):
        request = Request(record['url'], headers={'User-Agent': 'TazUO Skara material preview'})
        with urlopen(request, timeout=55) as response:
            raw = response.read()
        if not matches(raw):
            raise ValueError(f'Checksum mismatch in {record["url"]}')
        path.write_bytes(raw)

    with Image.open(path) as image:
        if image.size != (2048, 2048):
            raise ValueError(f'Expected a native 2048 × 2048 scan: {path}')
        return image.convert('RGB')


def save(rgb, folder, name):
    folder.mkdir(parents=True, exist_ok=True)
    base_color = name.endswith('-color')
    if name.endswith('-orm'):
        rgb = np.rint(rgb / 4) * 4
    elif name.endswith('-normal'):
        rgb = np.rint(rgb / 2) * 2
    image = Image.fromarray(np.uint8(np.clip(rgb + .5, 0, 255)))
    output = folder / f'{name}.webp'
    temp = output.with_suffix('.tmp')
    image.save(temp, format='WEBP', lossless=not base_color, quality=93, method=3)
    temp.replace(output)


def normal_map(data, slope):
    normal = data / 127.5 - 1
    normal[..., :2] *= slope
    normal[..., 2] = np.maximum(normal[..., 2], .14)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return (normal * .5 + .5) * 255


def assemble(key, sources, cache):
    variants, slope, roughness, contrast = SCAN_DATA[key]
    files = sources[key]['files']
    color, normal, orm = (read_scan(cache, sources[key]['asset'], role, files[role])
                          for role in ('color', 'normal', 'orm'))
    for size, folder_name in ((2048, '2k'), (1024, '1k')):
        folder = ROOT / 'pbr-scans' / folder_name
        dims = size, size
        base = color.resize(dims, Image.Resampling.LANCZOS)
        rgb = np.asarray(base, dtype=np.float32)
        lightness = rgb @ LUMA
        # Wrap the blur so pigment balancing doesn't create a seam at the tile edges.
        padding = size // 7
        wrapped = Image.fromarray(np.pad(np.asarray(base), ((padding, padding),
                                  (padding, padding), (0, 0)), mode='wrap'))
        low = wrapped.filter(ImageFilter.GaussianBlur(size / 26))
        display_light = np.asarray(low.crop((padding, padding, padding + size, padding + size)),
                                   dtype=np.float32) @ LUMA
        detail = display_light * .60 + (lightness - display_light)
        detail -= detail.mean()
        chroma = rgb - lightness[..., None]
        chroma -= chroma.mean(axis=(0, 1))
        for name in variants:
            with Image.open(ROOT / 'style' / f'{name}-color.png') as original:
                anchor = np.asarray(original.convert('RGB'), dtype=np.float32).mean(axis=(0, 1))
            adjusted = anchor + detail[..., None] * contrast + chroma * .24
            save(adjusted, folder, f'{name}-color')
        normal_values = np.asarray(normal.resize(dims, Image.Resampling.LANCZOS), dtype=np.float32)
        save(normal_map(normal_values, slope), folder, f'{key}-normal')
        source_data = np.asarray(orm.resize(dims, Image.Resampling.LANCZOS), dtype=np.float32) / 255
        ao = 1 - (1 - source_data[..., 0]) * .74
        surface = source_data[..., 1]
        rough = np.clip(roughness + (surface - np.median(surface)) * 1.12, .34, .99)
        save(np.stack((ao, rough, np.zeros_like(ao)), axis=-1) * 255, folder, f'{key}-orm')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    sources = json.loads((HERE / 'skara-scan-sources.json').read_text())
    for key in SCAN_DATA:
        assemble(key, sources, args.cache)
        print(f'{key}: native 2K + mobile 1K', flush=True)
