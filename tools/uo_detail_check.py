"""Review projected edges and detail independently of the production mask."""

import math

import cv2
import numpy as np
from PIL import Image


def scaffold_edges(cfg, directory, scale=4):
    # Coincident edges in the two native map layers. Exclude junctions and cut planes.
    specs = [
        ("upright-west", 43, 68, 39, 0, 1),
        ("upright-east", 43, 68, 42, 0, -1),
        ("near-upright", 59, 80, 24, 0, -1),
        ("rail-west", 39, 49, 74, -1, 1),
        ("rail-east", 41, 50, 78, -1, -1),
        ("deck-upper", 72, 82, 108, -1, 1),
        ("deck-lower", 99, 106, 139, -1, -1),
    ]
    layers = []
    origins = []
    for c in ["12B1", "12B2"]:
        m = cfg["items"][c]
        x, y, z = m["mapXYZ"]
        pos = np.array([22 * (x - y), 22 * (x + y) - 4 * z]) - m["logicalAnchor"]
        origins.append(pos)
    for c, pos in zip(["12B1", "12B2"], origins):
        xy = pos - np.min(origins, axis=0)
        if list(xy) != cfg["items"][c]["canvasPosition"]:
            raise ValueError("Map offset mismatch")
        board = Image.new("L", tuple(i * scale for i in cfg["sceneSize"]))
        board.paste(
            Image.open(directory / (c + ".png")).getchannel("A"), tuple(xy * scale)
        )
        layers.append(np.asarray(board, dtype=float) / 255)
    results = {}
    for name, start, end, b, k, sign in specs:
        rows = []
        for i in range(start * scale, end * scale):
            y = (i + 0.5) / scale
            expected = b + k * math.floor(y)
            pair = []
            for a in layers:
                v = a[i]
                idx = np.where(
                    ((v[:-1] - 0.5) * sign < 0) & ((v[1:] - 0.5) * sign > 0)
                )[0]
                pts = [
                    (j + 0.5 + (0.5 - v[j]) / (v[j + 1] - v[j])) / scale for j in idx
                ]
                near = [t for t in pts if abs(t - expected) < 1.5]
                pair.append(
                    min(near, key=lambda t: abs(t - expected)) if near else None
                )
            gap = None if None in pair else abs(pair[0] - pair[1]) / math.hypot(1, k)
            rows.append([y, *pair, gap])
        valid = [r[-1] for r in rows if r[-1] is not None]
        results[name] = {
            "samples": rows,
            "missing": len(rows) - len(valid),
            "max": max(valid, default=None),
        }
    peak = max(
        (e["max"] for e in results.values() if e["max"] is not None), default=None
    )
    return {
        "method": "alpha 0.5 crossing, projected normal, native px",
        "edges": results,
        "peak": peak,
        "passed": all(not e["missing"] and e["max"] < 0.03 for e in results.values()),
    }


def share_alpha(pieces, cfg, src, rgba, crop_for):
    # Solve a+b-ab=A in 8-bit source-over, retaining both antialiased edges.
    coverage = []
    for c in cfg["drawOrder"]:
        m = cfg["items"][c]
        mask = np.zeros((rgba.height, rgba.width), np.uint8)
        mask[crop_for(m)] = np.asarray(
            Image.open(src / m["file"])
            .getchannel("A")
            .resize(pieces[c].size, Image.Resampling.NEAREST)
        )
        legal = np.zeros_like(mask)
        legal[crop_for(m)] = 1
        coverage.append((cv2.dilate(mask, np.ones((5, 5), np.uint8)) > 0) & (legal > 0))
    both = coverage[0] & coverage[1]
    lut = []
    for value in range(256):
        v = 255 - math.sqrt(255 * (255 - value))
        choices = [
            (a, b)
            for a in range(max(0, int(v) - 2), min(256, int(v) + 4))
            for b in range(max(0, int(v) - 2), min(256, int(v) + 4))
            if a + b - (a * b + 127) // 255 == value
        ]
        lut.append(min(choices, key=lambda p: (abs(p[0] - p[1]), abs(p[0] - v))))
    for i, c in enumerate(cfg["drawOrder"]):
        crop = crop_for(cfg["items"][c])
        layer = np.array(pieces[c])
        orig = np.asarray(rgba)[crop]
        mask = both[crop] & (orig[:, :, 3] > 0)
        layer[mask] = orig[mask]
        layer[:, :, 3][mask] = np.asarray(lut, dtype=np.uint8)[orig[:, :, 3][mask], i]
        pieces[c] = Image.fromarray(layer)


def recipe(source, desc, material, attempt):
    x, y, r, b = source.getbbox()
    area = float((np.asarray(source)[:, :, 3] > 128).mean())
    box = (0, 0, *source.size)
    if area < 0.2 and "scaffold" not in desc.lower():
        pad = max(8, round(0.30 * max(r - x, b - y)))
        box = (x - pad, y - pad, r + pad, b + pad)
    kind = desc.lower()
    cn = 0.52
    denoise = 0.60
    if "chainmail" in kind:
        desc = (
            "one-piece woven medieval chainmail coif hood made entirely of thousands of tiny interlocking silver-grey forged steel rings, flexible chainmail fabric draping smoothly from rounded hood crown down over the neck and shoulders with zero solid plates, shadowed oval face opening showing dark chainmail interior, uniform fine metal maille mesh rings across the entire hood and mantle"
            if "coif" in kind
            else desc + ", flexible dense linked steel ring mesh"
        )
        cn = 0
        denoise = 0.66
    elif material == "paper":
        desc += ", individual ivory parchment cards with clear colored miniature ink drawings, crisp pale borders, preserve the layout and spacing"
        cn = 0.64
        denoise = 0.46
    elif material == "wood":
        desc += ", weathered oak grain, fitted joints, visible plank seams, preserve structural supports"
        cn = 0.76
        denoise = 0.57
    elif material == "stone":
        desc += ", natural fractured weathered stone, distinct mineral facets, fine pitting, hairline cracks"
    elif material == "fabric":
        desc += ", soft woven linen, corner folds, visible stitched seam, cloth weave"
    elif material == "metal":
        desc += ", detailed forged metal texture, realistic joints and fastenings"
    suffix = "orthographic top-down medieval RPG inventory item icon, exact original silhouette, orientation and proportions, photorealistic dark medieval fantasy 3D rendered prop, even diffuse studio illumination from upper left, clean natural object edges, isolated cutout on completely uniform pure solid white background"
    if "scaffold" in kind:
        suffix = (
            "orthographic 45 degree oblique projection, straight vertical posts, original bracing and deck alignment, "
            + suffix
        )
    if attempt:
        if "mesh" in attempt:
            cn = 0
            denoise = 0.70
            desc += ", uninterrupted flexible silver mail, many rows of tiny open interlinked steel loops in every fold"
        elif "coverage" in attempt or "tone" in attempt or "ink" in attempt:
            denoise = max(0.39, denoise - 0.07)
            cn = min(0.85, cn + 0.07) if cn else 0
            desc += ", " + correction(material, attempt[0])
        elif "texture" in attempt:
            denoise = min(0.73, denoise + 0.06)
            cn *= 0.65
            desc += ", fine repeating material detail throughout the interior, distinct small-scale texture"
        else:
            denoise = max(0.4, denoise - 0.06)
            desc += ", preserve all original interior highlights and colored markings"
    return {
        "box": box,
        "fill": area,
        "prompt": desc + ", " + suffix,
        "cn": cn,
        "denoise": denoise,
        "seed": 2026 if not attempt else 2117,
        "steps": 10,
    }


def mesh_score(final):
    """Local structure tensor. Dense crossing strands vs dominant parallel bands."""
    rgba = np.array(final)
    mask = (
        cv2.erode((rgba[:, :, 3] > 200).astype("uint8"), np.ones((7, 7), np.uint8)) > 0
    )
    gray = cv2.cvtColor(rgba, cv2.COLOR_RGBA2GRAY).astype("float32")
    dx = cv2.Sobel(gray, cv2.CV_32F, 1, 0)
    dy = cv2.Sobel(gray, cv2.CV_32F, 0, 1)

    def smooth(a):
        return cv2.GaussianBlur(a, (0, 0), 1)

    power = smooth(dx**2 + dy**2)
    direction = np.hypot(smooth(dx**2 - dy**2), smooth(2 * dx * dy)) / (power + 1)
    return (
        float(((direction[mask] < 0.45) & (power[mask] > 500)).mean())
        if mask.sum() >= 64
        else None
    )


def inspect(source, paint, final, desc):
    # Check generated interior before coverage blending, and again at delivery scale.
    source = np.asarray(source)
    native = source[:, :, 3] > 128
    measures = {}
    for name, img in [("paint", paint), ("final", final)]:
        rgb = np.array(img.convert("RGB"))
        mask = cv2.resize(
            native.astype("uint8"),
            (img.width, img.height),
            interpolation=cv2.INTER_NEAREST,
        )
        radius = max(1, round(img.width / source.shape[1] * 0.55))
        inside = cv2.erode(mask, np.ones((2 * radius + 1,) * 2, np.uint8)) > 0
        if inside.sum() < 32:
            inside = mask > 0
        lum = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype("float32")
        detail = abs(lum - cv2.GaussianBlur(lum, (0, 0), 1.5))
        fg = np.min(rgb, axis=2) < 237
        # Fraction of interior tiles with non-flat local detail.
        tile = max(4, int(min(img.size) / 32))

        def blocks(a, tile=tile):
            h, w = a.shape
            return (
                a[: h // tile * tile, : w // tile * tile]
                .reshape(h // tile, tile, w // tile, tile)
                .sum(axis=(1, 3))
            )

        count = blocks(inside)
        valid = count >= tile * tile * 0.25
        contrast = blocks(detail * inside) / np.maximum(1, count)
        ref = cv2.resize(
            rgb, (source.shape[1], source.shape[0]), interpolation=cv2.INTER_AREA
        )
        srcgray = cv2.cvtColor(source[:, :, :3], cv2.COLOR_RGB2GRAY)[native]
        dstgray = cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY)[native]
        corr = (
            float(np.corrcoef(srcgray, dstgray)[0, 1])
            if min(srcgray.std(), dstgray.std()) > 0
            else 0.0
        )
        measures[name] = {
            "nonWhite": float(fg[inside].mean()),
            "texture": float((contrast[valid] > 3).mean()) if valid.any() else 0.0,
            "fineContrast": float(detail[inside].mean()),
            "toneCorrelation": corr,
        }
    problems = []
    if "chainmail" in desc.lower():
        mesh = mesh_score(final)
        measures["mesh"] = mesh
        if mesh is None or mesh < 0.18:
            problems.append("mesh")
    if measures["paint"]["nonWhite"] < 0.8 and "tarot" not in desc.lower():
        problems.append("coverage")
    if (
        measures["paint"]["texture"] < (0.50 if "chainmail" in desc.lower() else 0.18)
        or measures["final"]["fineContrast"] < 2
    ):
        problems.append("texture")
    if measures["final"]["toneCorrelation"] < 0.25 and "chainmail" not in desc.lower():
        problems.append("tone")
    if "tarot" in desc.lower():
        a = source[:, :, :3].astype("float32")
        colored = native & (np.ptp(a, axis=2) > 45)
        ratio = (
            float((np.ptp(ref, axis=2)[colored] > 25).mean()) if colored.any() else 1.0
        )
        measures["inkRetention"] = ratio
        if ratio < 0.65:
            problems.append("ink")
    measures["issues"] = problems
    return measures


def correction(material, reason):
    goals = {
        "ink": "restore individual ink symbols and thin pale paper borders",
        "coverage": "preserve every thin part and filled interior, no detached fragments",
        "tone": "match original local colors and contrast",
        "identity": "preserve the depicted object type and number of separate pieces",
        "structure": "restore exact junctions, cutouts and occlusions",
        "material": "render the characteristic surface texture, avoid unrelated materials",
    }
    surfaces = {
        "wood": "oak end grain, continuous wood fibers across fitted joints",
        "metal": "detailed forged metal texture",
        "fabric": "soft woven cloth with fine creases",
        "paper": "thin matte paper with ink markings",
        "stone": "natural stone facets and mineral cracks",
    }
    return (
        goals.get(reason, "preserve the exact original silhouette")
        + ", "
        + surfaces.get(material, "faithful material")
    )
