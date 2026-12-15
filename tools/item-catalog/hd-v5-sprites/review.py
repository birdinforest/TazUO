"""Verify the delivered PNG bytes and render side-by-side contact sheets."""
from collections import Counter
from pathlib import Path
import argparse
import json
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from export import OUT, digest, write_json


CHANNELS = {'albedo': 'RGBA', 'normal': 'RGB', 'roughness': 'L', 'faces': 'L', 'ao': 'L'}
PALETTES = {'light': ('#eee8dc', '#3c382f'), 'dark': ('#252820', '#ece5d6')}
PANEL = (152, 139)
COLS = 3


def verify(items):
    channels = Counter()
    deviations = []
    for graphic, entry in items.items():
        meta = json.loads((OUT / 'sprites' / graphic / 'meta.json').read_text())
        assert all(meta[key] == value for key, value in entry.items()), graphic
        assert (OUT / meta['masterCrop']['nativeMaster']).exists(), graphic
        assert digest(OUT / meta['masterCrop']['board']) == meta['masterCrop']['boardSha256'], graphic
        assert digest(OUT / entry['original']) == entry['sourceSha256'], graphic
        with Image.open(OUT / entry['original']) as original:
            assert original.size == tuple(entry['sourceSizePx']), graphic
            assert original.convert('RGBA').getchannel('A').getbbox() == tuple(entry['sourceAlphaBBoxPx']), graphic
        assert entry['size4xPx'] == [value * 4 for value in entry['sourceSizePx']], graphic
        assert entry['anchor4xPx'] == [value * 4 for value in entry['worldAnchorPx']], graphic
        width, height = entry['sourceSizePx']
        assert entry['drawOffsetPx'] == [22 - width // 2, 44 - height], graphic
        assert set(entry['channels']) == set(CHANNELS), graphic
        maps = {}
        for channel, info in entry['channels'].items():
            path = OUT / info['file']
            assert digest(path) == info['sha256'], path
            with Image.open(path) as image:
                assert image.size == tuple(entry['size4xPx']) and image.mode == CHANNELS[channel], path
                maps[channel] = np.array(image)
            channels[channel] += 1
        albedo = maps['albedo']
        alpha = albedo[..., 3]
        visible = alpha != 0
        assert set(np.unique(alpha)) == {0, 255}, graphic
        assert not albedo[~visible, :3].any(), graphic
        assert np.array_equal(maps['faces'], visible * 85), graphic
        assert (maps['normal'][~visible] == (128, 128, 255)).all(), graphic
        decoded_normals = maps['normal'][visible].astype(np.float32) / 127.5 - 1
        assert np.max(np.abs(np.linalg.norm(decoded_normals, axis=1) - 1)) < .01, graphic
        assert (maps['ao'][~visible] == 255).all(), graphic
        assert (maps['roughness'][~visible] == 255).all(), graphic
        original_4x = [value * 4 for value in entry['sourceAlphaBBoxPx']]
        x0, y0, x1, y1 = entry['alphaBBox4xPx']
        assert original_4x[0] <= x0 < x1 <= original_4x[2], graphic
        assert original_4x[1] <= y0 < y1 <= original_4x[3], graphic
        if entry['automatedNotes']:
            deviations.append({'graphic':graphic,'notes':entry['automatedNotes']})
    return dict(channels), deviations


def sheet(rows, background, foreground, view):
    pw, ph = PANEL
    image = Image.new('RGBA', (pw * 2 * COLS, ph * math.ceil(len(rows) / COLS)), background)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=13)
    for n, (graphic, entry) in enumerate(rows):
        x, y = n % COLS * (pw * 2), n // COLS * ph
        draw.text((x + 9, y + 8), f'{graphic} {entry["name"][:24]}', fill=foreground, font=font)
        draw.text((x + 10, y + ph - 19), 'Original', fill=foreground, font=font)
        draw.text((x + pw + 10, y + ph - 19), 'HD ' + view, fill=foreground, font=font)
        raw = Image.open(OUT / entry['original']).convert('RGBA')
        new = Image.open(OUT / entry['channels']['albedo']['file']).convert('RGBA')
        if view == '1x':
            new = new.convert('RGBa').resize(raw.size, Image.Resampling.LANCZOS).convert('RGBA')
        else:
            factor = min((pw - 12) / new.width, (ph - 46) / new.height, 1)
            size = tuple(max(1, round(v * factor)) for v in new.size)
            raw = raw.resize(size, Image.Resampling.NEAREST)
            new = new.resize(size, Image.Resampling.LANCZOS)
        for col, sprite in enumerate((raw, new)):
            image.alpha_composite(sprite, (x + (pw - sprite.width) // 2 + col * pw,
                                           y + 24 + (ph - 46 - sprite.height) // 2))
    return image.convert('RGB')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--require-all', action='store_true')
    args = parser.parse_args()
    manifest = json.loads((OUT / 'manifest.json').read_text())
    items = manifest['items']
    if args.require_all and len(items) != manifest['scopeGraphics']:
        raise SystemExit('Missing art for some Graphics')
    channels, deviations = verify(items)
    out = OUT / 'reviews'
    out.mkdir(exist_ok=True)
    rows = sorted(items.items())
    pages = []
    for start in range(0, len(rows), 15):
        page = rows[start:start + 15]
        for tone, (background, foreground) in PALETTES.items():
            for view in ('4x', '1x'):
                path = out / f'{tone}-{view}-{page[0][0]}-{page[-1][0]}.png'
                sheet(page, background, foreground, view).save(path)
                pages.append(path.relative_to(OUT).as_posix())
    report = {'graphicsChecked':len(items), 'uniqueMasters':manifest['masterCount'],
              'verifiedChannels':channels, 'automatedNotes':deviations, 'contactSheets':pages}
    write_json(OUT / 'verification.json', report)
    print(f'{len(items)} Graphics; {sum(channels.values())} PNGs verified; {len(deviations)} marked for review')


if __name__ == '__main__':
    main()
