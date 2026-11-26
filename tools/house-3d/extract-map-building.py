"""Extract the selected Skara building's structural statics from TazUO map-0 MUL files."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent / 'assets' / 'map-building'
BOUNDS = (6906, 224, 6923, 234)
# The two camera-facing edge planes of an art tile are y+½ and x+½.
# Axes follow each Graphic's original image silhouette, rather than the building outline.
RULES = {}


def register(ids, kind, axis):
    for token in ids.split():
        RULES[int(token, 16)] = (kind, axis)


register('012A', 'timber-post', 'point')
register('012B', 'timber-corner', 'xy')
register('012D', 'brace-up', 'y')
register('012E', 'brace-up', 'x')
register('012F', 'brace-down', 'y')
register('0130', 'brace-down', 'x')
register('0133', 'timber-right', 'x')
register('0134', 'timber-left', 'y')
register('0136', 'timber-plain', 'x')
register('0137', 'timber-plain', 'y')
register('0138', 'timber-left', 'x')
register('0139', 'timber-right', 'y')
register('014B', 'gable-fill', 'y')
register('0156', 'casement', 'x')
register('0157', 'casement', 'y')
register('01FF', 'masonry-corner', 'xy')
register('0200', 'masonry-right', 'x')
register('0201', 'masonry-left', 'y')
register('0202', 'masonry-post', 'point')
register('0203', 'masonry-plain', 'x')
register('0204', 'masonry-plain', 'y')
register('0205', 'masonry-left', 'x')
register('0206', 'masonry-right', 'y')
register('0207', 'masonry-window', 'x')
register('020A', 'masonry-window', 'y')
register('04AB', 'floor', 'x')
register('05CE', 'ridge', 'x')
register('05CF', 'roof-south', '+y')
register('05D0', 'roof-north', '-y')
register('0750', 'footing', 'tile')
register('0752 0756 0757', 'stairs', '+x')
register('0881', 'rail', 'x')
register('0887', 'rail', 'y')


def read_at(file, offset, size):
    file.seek(offset)
    data = file.read(size)
    if len(data) != size:
        raise ValueError(f'{file.name}: truncated record at {offset}')
    return data


def placements(data):
    west, north, east, south = BOUNDS
    with (data / 'staidx0.mul').open('rb') as index, (data / 'statics0.mul').open('rb') as statics:
        for bx in range(west // 8, east // 8 + 1):
            for by in range(north // 8, south // 8 + 1):
                block = bx * 512 + by
                offset, length, _ = struct.unpack('<iii', read_at(index, block * 12, 12))
                if offset < 0 or length <= 0:
                    continue
                if length % 7:
                    raise ValueError(f'malformed static block {block}')
                chunk = read_at(statics, offset, length)
                for position in range(0, length, 7):
                    graphic, dx, dy, z, hue = struct.unpack_from('<HBBbH', chunk, position)
                    x, y = bx * 8 + dx, by * 8 + dy
                    if west <= x <= east and north <= y <= south and graphic in RULES:
                        yield dict(graphic=f'{graphic:04X}', x=x, y=y, z=z, hue=hue, staticsOffset=offset + position)


def tiledata(file, graphic):
    offset = 512 * 964 + graphic // 32 * 1316 + 4 + graphic % 32 * 41
    record = read_at(file, offset, 41)
    flags = struct.unpack_from('<Q', record)[0]
    height = record[20]
    priority_bias = -int(bool(flags & 0x1)) + int(height != 0) + int(bool(flags & 0x10000000000))
    return dict(name=record[21:].split(b'\0')[0].decode('ascii', 'replace'), height=height,
                priorityBias=priority_bias, partialHue=bool(flags & 0x40000))


def palette(hues, hue):
    hue = (hue & 0x7FFF) - 1
    offset = 4 + hue // 8 * 708 + hue % 8 * 88
    return struct.unpack_from('<32H', hues, offset)


def image_for(index, art, graphic, hue, hues, partial_hue):
    off, size, _ = struct.unpack('<iii', read_at(index, (0x4000 + graphic) * 12, 12))
    raw = read_at(art, off, size)
    w, h = struct.unpack_from('<HH', raw, 4)
    image = Image.new('RGBA', (w, h))
    table = palette(hues, hue) if hue else None
    for y in range(h):
        pos = 8 + h * 2 + struct.unpack_from('<H', raw, 8 + y * 2)[0] * 2
        x = 0
        while True:
            dx, count = struct.unpack_from('<HH', raw, pos)
            pos += 4
            if dx == count == 0:
                break
            x += dx
            for i in range(count):
                value = struct.unpack_from('<H', raw, pos + i * 2)[0]
                r, g, b = ((value >> shift) & 31 for shift in (10, 5, 0))
                if table and (not partial_hue or r == g == b):
                    r, g, b = ((table[r] >> shift) & 31 for shift in (10, 5, 0))
                image.putpixel((x + i, y), (r * 255 // 31, g * 255 // 31, b * 255 // 31, 255))
            x += count
            pos += count * 2
    return image


def digest(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for block in iter(lambda: file.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True, help='TazUO settings ultimaonlinedirectory')
    args = parser.parse_args()
    instances = sorted(placements(args.data), key=lambda p: p['staticsOffset'])
    graphics = {}
    sprites = {}
    variants = sorted({(p['graphic'], p['hue']) for p in instances})
    if not variants:
        raise ValueError('No matching structural Graphic records in the selected bounds')
    hues = (args.data / 'hues.mul').read_bytes()
    columns, cell_w, cell_h = 8, 72, 112
    atlas = Image.new('RGBA', (columns * cell_w, ((len(variants) + columns - 1) // columns) * cell_h))
    with (args.data / 'tiledata.mul').open('rb') as tiles, (args.data / 'artidx.mul').open('rb') as index, (
         args.data / 'art.mul').open('rb') as art:
        for i, (key, hue) in enumerate(variants):
            graphic = int(key, 16)
            tile = tiledata(tiles, graphic)
            kind, axis = RULES[graphic]
            graphics[key] = dict(**tile, kind=kind, axis=axis)
            image = image_for(index, art, graphic, hue, hues, tile['partialHue'] or bool(hue & 0x8000))
            w, h = image.size
            x, y = i % columns * cell_w + 1, i // columns * cell_h + 1
            if w + 2 > cell_w or h + 2 > cell_h:
                raise ValueError(f'{key} does not fit the atlas')
            atlas.paste(image, (x, y))
            sprites[f'{key}/{hue}'] = dict(rect=[x, y, w, h], anchor=[-(w // 2), 22 - h])
    OUT.mkdir(parents=True, exist_ok=True)
    atlas.save(OUT / 'sprites.png', optimize=True)
    sources = {name: digest(args.data / name) for name in
               ('map0.mul', 'staidx0.mul', 'statics0.mul', 'tiledata.mul', 'artidx.mul', 'art.mul', 'hues.mul')}
    payload = dict(map=0, bounds=list(BOUNDS), origin=[6914, 229, 0], graphics=graphics, sprites=sprites,
                   atlasSize=list(atlas.size), sources=sources, instances=instances)
    (OUT / 'building.json').write_text(json.dumps(payload, separators=(',', ':'), ensure_ascii=False) + '\n')
    print(f'{len(instances)} structural statics; {len(graphics)} Graphics; {len(variants)} sprite variants')


if __name__ == '__main__':
    main()
