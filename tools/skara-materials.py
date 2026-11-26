"""Author the original, tileable Skara material swatches. Requires Pillow."""
from math import cos, floor, hypot, pi, sin
from pathlib import Path
from random import Random

from PIL import Image

SIZE = 384
TILES = 4
OUT = Path(__file__).resolve().parents[1] / "src/ClassicUO.Client/Data/WorldMaterials/Skara"
rng = Random(31922)


def smooth(x):
    x = min(1, max(x, 0))
    return x * x * (3 - 2 * x)


def write(name, paint):
    image = Image.new("RGB", (SIZE, SIZE))
    image.putdata([
        tuple(round(max(0, min(value, 255))) for value in paint((x + .5) / SIZE, (y + .5) / SIZE))
        for y in range(SIZE) for x in range(SIZE)
    ])
    image.save(OUT / (name + ".png"), optimize=True)


# Two displaced rows of rounded river setts. Nearest-cell geometry determines
# the joints and an offset bevel, independent of any legacy pixel colours.
columns, rows = 6 * TILES, 6 * TILES
stones = [
    [(rng.uniform(-.25, .25), rng.uniform(-.28, .28), rng.uniform(-19, 17))
     for _ in range(columns)] for _ in range(rows)
]


def road(u, v):
    sx, sy = u * columns, v * rows
    candidates = []
    for j in range(floor(sy) - 1, floor(sy) + 2):
        for i in range(floor(sx) - 1, floor(sx) + 2):
            dx, dy, tone = stones[j % rows][i % columns]
            ax = sx - (i + .5 + (j % 2) * .5 + dx)
            ay = sy - (j + .5 + dy)
            candidates.append((hypot(ax, ay), ax, ay, tone))
    candidates.sort()
    d, x, y, tone = candidates[0]
    joint = smooth((candidates[1][0] - d - .045) * 10)
    rim = smooth((candidates[1][0] - d - .025) * 15) - joint
    lit_edge = rim * max(0, -x - .72 * y) * 104
    grain = rng.uniform(-4, 4)
    value = 17 + joint * (47 + tone - 26 * y - 10 * x + grain) + lit_edge
    return value * .79, value * .99, value * 1.34


SHINGLE_COLUMNS = 4 * TILES
SHINGLE_ROWS = 4 * TILES
shingles = [[rng.uniform(-15, 15) for _ in range(SHINGLE_COLUMNS)] for _ in range(SHINGLE_ROWS)]


def shingles_surface(u, v, slate=False):
    courses = v * SHINGLE_ROWS
    index = floor(courses)
    lane = (u * SHINGLE_COLUMNS + (index % 2) * .5 + .09*sin(index*pi/2)) % SHINGLE_COLUMNS
    x, y = lane % 1, courses % 1
    sweep = sin(pi * x)
    open_course = smooth((y - .05) * 6)
    gap = smooth(min(x, 1 - x) * 14)
    glaze = sweep ** .6 * (1 - y) * 23
    lip = max(0, 1 - abs(y - .79 - sweep * .12) * 12) * 31
    texture = sin(u * 2 * pi * 67 + sin(v * 2 * pi * 16)) * 5 + rng.uniform(-4, 4)
    material = 26 + gap * open_course * (54 + glaze + lip + texture + shingles[index][floor(lane)])
    if slate:
        return material * .71, material * .85, material * 1.21
    return material * 1.27, material * .92, material * .81


def noise_grid(size):
    return [[rng.uniform(-1, 1) for _ in range(size)] for _ in range(size)]


def noise(grid, u, v):
    size = len(grid)
    tx, ty = u * size, v * size
    x, y = floor(tx), floor(ty)
    ax, ay = smooth(tx - x), smooth(ty - y)
    here, next_row = grid[y % size], grid[(y + 1) % size]
    left, right = x % size, (x + 1) % size
    low = (1 - ax) * here[left] + ax * here[right]
    high = (1 - ax) * next_row[left] + ax * next_row[right]
    return (1 - ay) * low + ay * high


lime_body, lime_grit, grass_clumps, grass_roots = (noise_grid(n) for n in (15, 81, 11, 63))


def plaster(u, v):
    grit = noise(lime_grit, u, v)
    pits = 26 * max(0, -.22 - grit)
    aggregate = 19 * noise(lime_body, u, v) + 11 * grit
    value = 129 + aggregate - pits + rng.uniform(-9, 9)
    return value * .94, value * .98, value * 1.09


def masonry(u, v):
    band = v * 3
    row = floor(band)
    stagger = (u * 2 + row / 3) % 1
    face = min(stagger, 1-stagger, band % 1, 1-band % 1)
    joint = smooth((face - .018) * 20)
    bevel = (smooth(face * 25) - joint) * (25 if band % 1 < .5 else -12)
    value = 44 + joint * (67 + 8*sin(2*pi*(7*u+5*v)) + rng.uniform(-8, 8)) + bevel
    return value * .92, value * 1.01, value * 1.14


def grass(u, v):
    blades = max(0, sin(2*pi*(111*u + 23*v + .18*sin(2*pi*33*v)))) ** 7
    tips = max(0, cos(2*pi*(43*u - 61*v))) ** 3
    clumps = noise(grass_clumps, u, v)
    roots = noise(grass_roots, u, v)
    value = 35 + 5 * clumps + 7 * roots + blades * tips * 29 + rng.uniform(-7, 7)
    return value * .51, value * 1.41, value * .72


def thatch(u, v):
    bundles = (1 + cos(2*pi*(21*u+.14*sin(2*pi*11*v)))) / 2
    fibres = (1 + sin(2*pi*(149*u + .34*sin(2*pi*11*v)))) / 2
    ends = max(0, cos(2*pi*(15*v + .39*cos(2*pi*21*u)))) ** 8
    value = 51 + 25*bundles + 23*fibres - 17*ends + rng.uniform(-5, 5)
    return value * 1.22, value * .99, value * .66


def water(u, v):
    warp = .17*sin(2*pi*(11*u+9*v))
    a = abs(sin(2*pi*(19*u+11*v+warp)))
    b = abs(sin(2*pi*(9*u-23*v-warp)))
    crest = (1 - min(a, b)) ** 10 * (.36 + .64 * (1 - max(a, b)))
    depth = (1 + cos(2*pi*(u+v))) / 2
    return 9+14*crest, 38+19*depth+109*crest, 73+24*depth+151*crest


def ember(u, v):
    heat = sin(2*pi*(3*u+v)) * cos(2*pi*(2*v-u)) + rng.uniform(-.23, .23)
    bright = smooth((heat+.05)*1.25)
    return 145+110*bright, 37+150*bright, 11+67*bright


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, painter in (("Road", road), ("Roof", shingles_surface),
                          ("Slate", lambda u, v: shingles_surface(u, v, True)),
                          ("Plaster", plaster), ("Steps", masonry), ("Stone", masonry),
                          ("Grass", grass), ("Thatch", thatch), ("Water", water),
                          ("Ember", ember)):
        write(name, painter)
