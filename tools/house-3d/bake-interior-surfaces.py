"""Bake screenshot-calibrated PBR surfaces from the existing CC0 scans and authored detail."""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent / 'assets' / 'map-building'
SOURCE = ROOT / 'pbr-scans' / '2k'
OUT = ROOT / 'interior' / 'surfaces'
SIZE = 2048
LUMA = np.array([.2126, .7152, .0722], dtype=np.float32)


def scan(name):
    with Image.open(SOURCE / f'{name}.webp') as image:
        return np.asarray(image.convert('RGB'), dtype=np.float32) / 255


def noise(rng, columns, rows):
    grid = rng.uniform(-1, 1, (rows, columns)).astype(np.float32)
    wrapped = np.pad(grid, 3, mode='wrap')
    enlarged = Image.fromarray(wrapped).resize((SIZE, SIZE), Image.Resampling.BICUBIC,
                                                box=(3, 3, columns + 3, rows + 3))
    return np.asarray(enlarged)


def rgb(color, variation):
    return np.array(color, dtype=np.float32) / 255 + variation[..., None]


def final_maps(name, color, height, ao, roughness, metalness=0, source_normal=None):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * .5
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * .5
    ones = np.ones_like(height)
    normal = np.stack((-dx, dy, ones), axis=-1)
    if source_normal is not None:
        normal[..., :2] += (source_normal[..., :2] * 2 - 1) * .68
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    orm = np.stack((ao * ones, roughness * ones, metalness * ones), axis=-1)
    for size in (1024, SIZE):
        folder = OUT / f'{size // 1024}k'
        folder.mkdir(parents=True, exist_ok=True)
        for role, values in (('color', color), ('normal', normal), ('orm', orm)):
            if role == 'normal':
                if size != SIZE:
                    values = np.stack([np.asarray(Image.fromarray(values[..., c]).resize(
                        (size, size), Image.Resampling.BOX)) for c in range(3)], axis=-1)
                    values /= np.linalg.norm(values, axis=-1, keepdims=True)
                values = values * .5 + .5
            encoded = np.clip(values * 255, 0, 255)
            if role != 'color':
                encoded = np.clip(np.rint(encoded / 3) * 3, 0, 255)
            image = Image.fromarray(np.uint8(encoded + .5))
            if image.width != size:
                image = image.resize((size, size), Image.Resampling.BOX)
            output = folder / f'{name}-{role}.webp'
            temporary = output.with_suffix('.tmp')
            image.save(temporary, format='WEBP', quality=90, lossless=role != 'color', method=3)
            temporary.replace(output)
    print(name, flush=True)


def wood(rng):
    source = scan('oak-color') @ LUMA
    surface = scan('oak-normal')
    y, x = np.ogrid[:SIZE, :SIZE]
    fibers = noise(rng, 132, 35)
    broad = noise(rng, 17, 10)
    pores = noise(rng, 292, 63)
    patina = noise(rng, 8, 12) * .66 + noise(rng, 26, 27) * .34
    warp = noise(rng, 9, 7) * 31 + noise(rng, 22, 8) * 10
    knots = np.zeros((SIZE, SIZE), dtype=np.float32)
    for cx, cy, width, length in ((298, 1042, 39, 112), (984, 1790, 52, 154), (1630, 422, 31, 79)):
        dx = ((x - cx + SIZE // 2) % SIZE - SIZE // 2) / width
        dy = ((y - cy + SIZE // 2) % SIZE - SIZE // 2) / length
        radial = dx * dx + dy * dy
        warp += 36 * np.tanh(dx) * np.exp(-radial * .46)
        rings = .55 + .45 * np.cos(np.sqrt(radial) * 16)
        knots += np.exp(-radial * 1.6) * rings
    grain = np.maximum(-fibers - .24, 0) * .98
    grain += np.maximum(np.cos((x + warp) * np.pi * 2 * 39 / SIZE), 0) ** 18 * .24
    splitting = np.maximum(-noise(rng, 190, 18) - .61, 0) * np.maximum(patina + .5, 0)
    hue = source - source.mean()
    detail = hue * .24 + broad * .077 + pores * .024 + patina * .094 - grain * .088 - knots * .23 - splitting * .32
    height = fibers * .39 + pores * .39 - grain * .98 + broad * .44 - knots * 2.8 - splitting * 2.2
    ao = 1 - grain * .20 - knots * .40 - splitting * .24
    # Keep the floor subdued at room scale. Board boundaries carry the strong lines.
    floor_detail = hue * .15 + fibers * .036 + broad * .020 + patina * .018 - grain * .041 - knots * .065 - splitting * .09
    floor_height = fibers * .34 + pores * .21 - grain * .41 - splitting * .91 - knots * .72
    final_maps('old-planks', rgb((77, 55, 42), floor_detail), floor_height, ao,
               .92 + patina * .035 + grain * .038, source_normal=surface)
    final_maps('joinery', rgb((179, 151, 122), detail), height * 1.10, ao,
               .88 + patina * .09 + grain * .08, source_normal=surface)


def plaster(rng):
    pigment = scan('plaster-color') @ LUMA
    aggregate = noise(rng, 285, 248)
    limewash = noise(rng, 34, 29)
    chips = noise(rng, 112, 120)
    pits = np.maximum(-chips - .30, 0)
    patches = np.random.default_rng(730)
    bloom = noise(patches, 9, 12) * .61 + noise(patches, 21, 27) * .39
    clouds = bloom + limewash * .24
    lime = np.clip((clouds + .26) / .58, 0, 1)
    lime = lime * lime * (3 - 2 * lime)
    erosion = np.maximum(noise(rng, 15, 18) + limewash * .27 - .43, 0)
    variation = (pigment - pigment.mean()) * .49 + (lime - lime.mean()) * .10
    variation += limewash * .022 + aggregate * .033 - pits * .094 - erosion * .083
    # Broken limewash leaves thin rims and shallower patches of exposed render.
    peeling = noise(patches, 17, 26) * .72 + noise(patches, 46, 54) * .28 + chips * .09
    exposed = np.clip((peeling - .19) * 7, 0, 1)
    flake_rim = np.exp(-((peeling - .19) * 39) ** 2)
    variation += flake_rim * .075 - exposed * .071
    final_maps('lime-render', rgb((227, 213, 186), variation),
               aggregate * .43 - pits * .93 + limewash * .39 - erosion * 1.11
               - exposed * 2.65 + flake_rim * 1.05,
               1 - pits * .20 - erosion * .047 - exposed * .043,
               .90 + pits * .060 + limewash * .033 + exposed * .042,
               source_normal=scan('plaster-normal'))


def masonry(rng):
    plaster(rng)
    pigment = scan('stair-color') @ LUMA
    chips = noise(rng, 106, 95)
    aggregate = noise(rng, 364, 333)
    mica = np.maximum(aggregate - .28, 0)
    pits = np.maximum(-chips - .24, 0)
    grain_rng = np.random.default_rng()
    grain_rng.bit_generator.state = rng.bit_generator.state
    mottles = noise(grain_rng, 26, 41)
    variation = (pigment - pigment.mean()) * .83 + chips * .099 + aggregate * .098 + mica * .065 + mottles * .068
    final_maps('granite', rgb((140, 141, 132), variation),
               aggregate * .56 + chips * .7 - pits * .9, 1 - pits * .31,
               .84 + pits * .18 - mica * .26, source_normal=scan('stone-normal'))


def small_surfaces(rng):
    mottles = noise(rng, 38, 41)
    pores = noise(rng, 300, 325)
    oxidation = np.maximum(noise(rng, 21, 28) + .26 * mottles, 0)
    final_maps('cast-metal', rgb((208, 193, 162), mottles * .05 + pores * .04 - oxidation * .32),
               pores * .47 - oxidation * .92, 1 - oxidation * .14, .54 + oxidation * .42, .91 - oxidation * .55)
    final_maps('hide-paper', rgb((222, 216, 199), mottles * .073 + pores * .047),
               pores * .44 + mottles * .5, 1 - np.maximum(-pores, 0) * .09, .8 + mottles * .095)
    y, x = np.ogrid[:SIZE, :SIZE]
    warp = np.cos(x * 2 * np.pi * 127 / SIZE)
    weft = np.cos(y * 2 * np.pi * 125 / SIZE)
    weave = warp * .55 + weft * .55 + warp * weft * .4
    final_maps('woven-linen', rgb((223, 220, 207), weave * .047 + mottles * .037 + pores * .026),
               weave * .62 + pores * .28, 1 - np.maximum(-weave, 0) * .13, .9 + weave * .05)
    bedspread()


def bedspread():
    rng = np.random.default_rng(382)
    y, x = np.ogrid[:SIZE, :SIZE]
    warp = np.cos(x * 2 * np.pi * 143 / SIZE)
    weft = np.cos(y * 2 * np.pi * 137 / SIZE)
    weave = warp * .53 + weft * .53 + warp * weft * .38
    fibers = noise(rng, 320, 340)
    wash = noise(rng, 38, 42)
    small = noise(rng, 121, 119)
    pattern = noise(rng, 57, 77)
    flecks = np.clip((pattern + small * .73 - .27) * 3.6, 0, 1)
    contrast = weave * .030 + wash * .040 + fibers * .038 - flecks * .22
    base = rgb((123, 142, 146), contrast)
    final_maps('brocade', base, weave * .57 + fibers * .34 - flecks * .61,
               1 - np.maximum(-weave, 0) * .12 - flecks * .06, .88 + weave * .046)


if __name__ == '__main__':
    rng = np.random.default_rng(2461)
    wood(rng)
    masonry(rng)
    small_surfaces(rng)
