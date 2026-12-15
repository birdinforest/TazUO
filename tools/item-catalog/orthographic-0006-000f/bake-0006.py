#!/usr/bin/env python3
"""Bake original oak and iron maps for 0x0006; the sprite supplies visual reference."""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "art/item/0006-material-v3/textures"


def noise(u, v, nx, ny, rng):
    grid = rng.random((ny + 1, nx + 1))
    x, y = u * nx, v * ny
    ix, iy = x.astype(int), y.astype(int)
    a, b = x - ix, y - iy
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    return ((grid[iy, ix] * (1 - a) + grid[iy, ix + 1] * a) * (1 - b)
            + (grid[iy + 1, ix] * (1 - a) + grid[iy + 1, ix + 1] * a) * b)


def wood(role, u, v, aged, row):
    rng = np.random.default_rng(1507 + row * 13 + {"boards": 1, "rails": 2, "casing": 3}[role])
    long = noise(u, v, 16, 5, rng)
    finer = noise(u, v, 38, 11, rng)
    grain = noise(u, v, 65, 17, rng)
    porous = noise(u, v, 77, 89, rng)
    broad = noise(u, v, 5, 13, rng)
    stains = noise(u, v, 8, 23, rng)
    drift = (noise(u, v, 6, 5, rng) - .5) * .046
    distance = np.minimum(u + drift * .26, 1 - u - drift * .26)
    if role == "boards":
        dyes = [[112, 86, 66], [129, 102, 78], [119, 91, 70], [127, 96, 73], [106, 79, 61], [135, 104, 79]]
        base = np.array(dyes[row], dtype=float)
        seam = np.exp(-np.maximum(0, distance - .010) * 37)
        wear = np.exp(-((distance - .073) / .052) ** 2) * (.24 + finer * .76)
    else:
        base = np.array([139, 110, 83] if role == "rails" else [149, 116, 91], dtype=float)
        seam = .40 * np.exp(-np.maximum(0, distance) * 44)
        wear = np.exp(-np.maximum(0, distance) * (12 if role == "casing" else 16)) * (.43 + finer * .57)
        wear *= .74 + .45 * noise(u, v, 11, 13, rng)
    torch = 1.0 if aged else .55
    groove = np.maximum(.49 - long, 0) * (.30 + .74 * finer)
    crack = np.maximum(.28 - finer, 0) * np.maximum(.55 - broad, 0) * 3
    dirt = np.maximum(.61 - broad, 0) * np.maximum(.70 - porous, 0)
    figure = (long - .5) * .23 + (finer - .5) * .18 + (porous - .5) * (.34 if aged else .15)
    value = (1 if aged else 1.09) + figure - seam * (.65 if aged else .47) - groove * .40 - torch * (crack + dirt * .54)
    salt = np.maximum(stains * .69 + broad * .31 - .52, 0) * (.34 + finer * .66)
    value += (stains - .5) * (.32 if aged else .075)
    rgb = base * value[..., None]
    rgb += wear[..., None] * np.array([45, 45, 42]) * (.98 if aged else .39)
    rgb += salt[..., None] * np.array([43, 50, 55]) * (1 if aged else .20)
    # Grayed rubbed wood and patchy dirt are albedo features; light is supplied in Three.js.
    patina = np.maximum(grain + broad * .32 - .67, 0) * (.37 if aged else .07)
    rgb = rgb * (1 - patina[..., None]) + patina[..., None] * np.array([136, 129, 116])
    surface = long * .24 + finer * .11 + porous * .041 - crack * .25 - seam * .19
    orm = np.stack([np.clip(1 - .57 * seam - .38 * crack, .30, 1),
                    np.clip((.84 if aged else .69) + dirt * .3 - wear * .20, .40, .98),
                    np.zeros_like(u)], axis=-1)
    return rgb, surface, orm


def iron(u, v, aged):
    rng = np.random.default_rng(490)
    specks = noise(u, v, 23, 25, rng)
    edge = np.minimum.reduce([u, 1 - u, v, 1 - v])
    lip = np.exp(-((edge - .145) / .095) ** 2) * (.60 + specks * .40)
    variation = (specks - .5) * (16 if aged else 9)
    highlight = lip * (51 if aged else 54) + variation
    rgb = np.array([58, 68, 74]) + highlight[..., None] * np.array([.77, .91, 1])
    h = np.minimum(.19, edge) * 3 + specks * (.049 if aged else .022)
    roughness = (.55 if aged else .42) - lip * .13 + specks * .06
    return rgb, h, np.stack([.65 + np.clip(edge, 0, .35), roughness, .62 + lip * .28], axis=-1)


def bake(role, size, aged):
    # Every board occupies a separate padded region of the board atlas.
    count = 6 if role == "boards" else 1
    images = [[], [], []]
    for row in range(count):
        width = (row + 1) * size // count - row * size // count
        u, v = np.meshgrid((np.arange(width) + .5) / width, (np.arange(size) + .5) / size)
        rgb, relief, orm = iron(u, v, aged) if role == "iron" else wood(role, u, v, aged, row)
        dy, dx = np.gradient(relief.astype(np.float32))
        dx *= width * (.056 if role == "iron" else .041)
        dy *= size * (.056 if role == "iron" else .010)
        mag = np.sqrt(1 + dx * dx + dy * dy)
        normal = (np.stack([-dx / mag, dy / mag, 1 / mag], axis=-1) + 1) * 127.5
        for channels, image in zip(images, [rgb, normal, orm * 255]):
            channels.append(image)
    return [np.uint8(np.clip(np.concatenate(slices, axis=1), 0, 255).round()) for slices in images]


def main():
    for lod, size in (("high", 1024), ("low", 256)):
        folder = OUT / lod
        folder.mkdir(parents=True, exist_ok=True)
        for condition in ("new", "aged"):
            for role in ("boards", "rails", "casing", "iron"):
                for channel, texture in zip(("albedo", "normal", "orm"), bake(role, size, condition == "aged")):
                    Image.fromarray(texture).save(folder / f"{role}-{condition}-{channel}.png")


if __name__ == "__main__":
    main()
