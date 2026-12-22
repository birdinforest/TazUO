"""Use the MUL palette, its exact frequencies and Hue mask for the 4x texture."""

import cv2 as cv
import numpy as np
from edges import anomalies, inspect_edge
from export import extend


def expand(src):
    return src.repeat(4, axis=0).repeat(4, axis=1)


def zones(rgb):
    """Never transfer neutral Hue pixels, saturated colors or key-like pigments across zones."""
    hue, sat, val = cv.split(cv.cvtColor(rgb, cv.COLOR_RGB2HSV))
    sector = 2 + ((hue.astype(int) + 10) % 180) // 20
    return np.where(sat == 0, 0, np.where((sat < 55) | (val < 20), 1, sector))


def lock_color(native, texture):
    """Rank colors inside their original regions using the aligned PC26 relief."""
    visible = native[:, :, 3] > 0
    h, w = visible.shape
    size = (w * 4, h * 4)
    if (
        texture.shape != (h * 4, w * 4, 3)
        or not np.isin(native[:, :, 3], [0, 255]).all()
    ):
        raise ValueError("Expected 4x texture and binary native coverage")
    base = extend(native[:, :, :3], visible)
    pigment = expand(base)
    alpha = expand(native[:, :, 3])
    mask = alpha > 0
    group = expand(zones(base))
    source = cv.cvtColor(base, cv.COLOR_RGB2GRAY).astype(np.float32)
    original = cv.resize(source, size, interpolation=cv.INTER_CUBIC)
    master = cv.cvtColor(texture, cv.COLOR_RGB2GRAY).astype(np.float32)

    def z(a):
        return (a - a[mask].mean()) / max(5, a[mask].std())

    def detail(a):
        return a - cv.GaussianBlur(a, (0, 0), 8)

    guide = (
        0.55 * z(original)
        + 0.85 * z(master)
        + 0.27 * z(detail(master))
        + 0.15 * z(detail(original))
    )
    # Preserve all original purple pixels at their precise positions. If a new
    # isolated highlight appears, keep its native neighborhood and rerank the rest.
    pinned = anomalies(np.dstack((pigment, alpha)))[3]
    for attempt in range(4):
        select = mask & ~pinned
        rgb = pigment[select]
        order = np.lexsort((rgb @ np.float32([0.213, 0.715, 0.072]), group[select]))
        dest = np.lexsort((guide[select], group[select]))
        out = np.empty_like(rgb)
        out[dest] = rgb[order]
        result = pigment.copy()
        result[select] = out
        isolated = anomalies(np.dstack((result, alpha)))[2]
        if not isolated.any():
            return result, alpha
        # Restore whole native texels, so a lone glint cannot remain on the rim.
        y, x = np.where(isolated)
        region = np.zeros_like(visible)
        region[y // 4, x // 4] = True
        pinned |= expand(
            cv.dilate(region.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        )
    raise ValueError("Unresolved isolated glint")


def palette(rgb):
    keys = rgb.astype(np.uint32) @ np.uint32([65536, 256, 1])
    return np.sort(keys)


def validate(native, rgba):
    h, w = native.shape[:2]
    if rgba.shape != (4 * h, 4 * w, 4) or not np.array_equal(
        rgba[:, :, 3], expand(native[:, :, 3])
    ):
        raise ValueError("Coverage changed")
    visible = native[:, :, 3] > 0
    mask = rgba[:, :, 3] > 0
    original = native[:, :, :3]
    rgb = rgba[:, :, :3]
    if not np.array_equal(palette(original[visible]).repeat(16), palette(rgb[mask])):
        raise ValueError("Changed RGB palette or frequency")
    if not np.array_equal(expand(zones(original))[mask], zones(rgb)[mask]):
        raise ValueError("Changed color region or neutral Hue mask")
    ref_key = expand(anomalies(native)[3])
    key = anomalies(rgba)[3]
    if not np.array_equal(key, ref_key) or not np.array_equal(
        rgb[key], expand(original)[key]
    ):
        raise ValueError("Changed purple or key spill")
    checks = inspect_edge(rgba)
    checks["nativePurple"] = int(ref_key.sum())
    checks["magenta"] = int((key & ~ref_key).sum())
    metrics = {
        "pixels": int(visible.sum()),
        "rgbSum": original[visible].sum(axis=0).tolist(),
        "paletteSize": int(np.unique(palette(original[visible])).size),
        "redistributed": int(
            np.count_nonzero(np.any(rgb != expand(original), axis=2) & mask)
        ),
    }
    return checks, metrics
