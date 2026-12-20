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


# UO ground axes (22,22), (-22,22). Never infer camera pitch or rotate the sprite.
PROJECTION = (
    "UO parallel projection, 45-degree screen ground axes, upright geometry stays vertical, "
    "preserve source orientation and foreshortening, no perspective convergence, "
)
# Reference master finish, with the UO screen-space convention spelled out.
REFERENCE_STYLE = (
    PROJECTION + "exact original projection angle, "
    "silhouette, "
    "scale and canvas placement, "
    "photorealistic dark medieval fantasy 3D rendered prop, "
    "Diablo II Resurrected and Baldurs Gate 3 item icon aesthetic, "
    "authentic weathered matte-satin PBR surface with fine micro-scratches, "
    "realistic patina and tactile wear, "
    "even diffuse studio illumination from upper left, "
    "clean sharp natural object edges, "
    "isolated cutout on completely uniform pure solid white background"
)

# Describe surfaces, not extra geometry. Mixed objects need more than one material.
SURFACES = {
    "stone bench": "dressed sandstone slab, subtle mineral mottling, fine pores and worn bevels",
    "raw fish steak": "moist sliced fish flesh, fine curved muscle fibres, pale marbling and dark skin",
    "fruit basket": "tightly interlaced over-under wicker strands, individually textured fruit skins and leaf veins",
    "small crate": "rough sawn oak boards, fine directional grain, recessed plank seams and worn corners",
    "lantern": "aged metal frame and hanging ring, oxidized edges, translucent mottled glass panes",
    "stool": "worn timber seat with end grain, wooden legs and fitted cross braces",
    "wooden bench": "aged timber planks, fine longitudinal wood grain, knots and worn edges",
    "chair": "aged hardwood frame with distinct grain, preserve original seat material and edge relief",
}


def recipe(source, desc, material, attempt):
    x, y, r, b = source.getbbox()
    area = float((np.asarray(source)[:, :, 3] > 128).mean())
    box = (0, 0, *source.size)
    if area < 0.2 and "scaffold" not in desc.lower():
        pad = max(8, round(0.30 * max(r - x, b - y)))
        box = (x - pad, y - pad, r + pad, b + pad)
    kind = desc.lower()
    cn = 0.52
    special = "chainmail" in kind or "scaffold" in kind or material in ("paper", "fabric")
    denoise = 0.60 if special else 0.68
    if "chainmail" in kind:
        desc = (
            "one-piece woven medieval chainmail coif hood made entirely of thousands of tiny interlocking silver-grey forged steel rings, flexible chainmail fabric draping smoothly from rounded hood crown down over the neck and shoulders with zero solid plates, shadowed oval face opening showing dark chainmail interior, uniform fine metal maille mesh rings across the entire hood and mantle"
            if "coif" in kind
            else desc + ", flexible dense linked steel ring mesh"
        )
        cn = 0
        denoise = 0.66
    elif "tarot" in kind:
        desc += ", individual ivory parchment cards with clear colored miniature ink drawings, crisp pale borders, preserve the layout and spacing"
        cn = 0.64
        denoise = 0.46
    elif material == "paper":
        desc += ", fine paper fibres, crisp original markings and edges"
        cn, denoise = 0.64, 0.46
    elif kind in SURFACES:
        desc += ", " + SURFACES[kind]
        if kind == "chair":
            # Distinguish pale neutral seats from all-wood variants.
            pixels = np.asarray(source)
            rgb = pixels[:, :, :3]
            opaque = pixels[:, :, 3] > 128
            gray = (np.ptp(rgb, axis=2) < 20) & (rgb.mean(axis=2) > 70)
            if (gray & opaque).sum() > 0.15 * opaque.sum():
                desc += ", pale gray upholstered seat, raised inset border and fine woven cloth"
    elif material == "wood":
        desc += ", natural directional wood fibres, worn edges, preserve existing joints"
        if special:
            cn = 0.76
            denoise = 0.57
    elif material == "stone":
        desc += ", natural mineral grain, subtle mottling, preserve the existing stone finish"
    elif material == "fabric":
        desc += ", fine textile weave, natural folds, preserve existing seams"
    elif material == "metal":
        desc += ", fine metal texture, varied sheen and wear along existing edges"
    elif material == "water":
        desc += ", translucent liquid, fine surface ripples and natural reflections"
    else:
        desc += ", preserve visible material boundaries, fine surface relief and original local colors"
    suffix = REFERENCE_STYLE
    if "scaffold" in kind:
        desc += ", straight vertical posts, original bracing and deck alignment"
    if attempt:
        if set(COLOR_ISSUES).intersection(attempt) or "jaggies" in attempt:
            if "jaggies" in attempt:
                cn *= .7
            desc += ", " + ", ".join(correction(material, issue)
                                      for issue in (*COLOR_ISSUES, "jaggies") if issue in attempt)
        elif "mesh" in attempt:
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
    if not special:
        denoise = min(.74, max(.68, denoise))
        cn = min(.52, max(.35, cn))
    return {
        "box": box,
        "fill": area,
        "prompt": desc + ", " + suffix,
        "cn": cn,
        "denoise": denoise,
        "seed": 2117 if attempt else (2026 if special else 108),
        "steps": 10 if special else 9,
        "profile": "special-v3" if special else "reference-v1",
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


def edge_error(source, final):
    """Independent readback in straight RGB. Light-colored material is valid."""
    src = np.asarray(source.convert("RGBA"), dtype=np.float32)
    mask = src[:, :, 3] / 255
    weight = cv2.resize(mask, final.size, interpolation=cv2.INTER_LINEAR)
    color = cv2.resize(src[:, :, :3] * mask[..., None], final.size,
                       interpolation=cv2.INTER_LINEAR) / np.maximum(weight[..., None], 0.001)
    rgba = np.asarray(final.convert("RGBA"), dtype=np.float32)
    support = cv2.GaussianBlur(rgba[:, :, 3] / 255, (0, 0), 1.25, borderType=cv2.BORDER_REPLICATE)
    band = (rgba[:, :, 3] > 0) & (support < 0.595)
    return np.max(rgba[:, :, :3] - color, axis=2)[band]


def check_edge(source, final):
    errors = edge_error(source, final)
    if np.any(errors > 1.1):
        raise ValueError("Semi-transparent edge RGB exceeds native foreground")


# Compare corresponding visible areas, not the white studio background or hidden RGB.
COLOR_LIMITS = {"hue": 12., "luma": 12., "chroma": 20.}
COLOR_ISSUES = ("darkening", "brightening", "hue-shift", "chroma-shift", "no-overlap")


def color_shift(source, final):
    ref = np.asarray(source, np.float32)
    out = np.asarray(final, np.float32)
    size = (ref.shape[1], ref.shape[0])
    def fields(img):
        alpha = img[..., 3] / 255
        rgb = img[..., :3] * alpha[..., None]
        # Area reduction before light spatial averaging suppresses dithering.
        def pool(channel):
            return blur_color(cv2.resize(channel, size, interpolation=cv2.INTER_AREA))
        a = pool(alpha)
        return pool(rgb) / np.maximum(a[..., None], 1e-6), a
    def blur_color(x):
        return cv2.GaussianBlur(x, (0, 0), .85, borderType=cv2.BORDER_REPLICATE)
    a, wa = fields(ref)
    b, wb = fields(out)
    w = np.minimum(wa, wb)
    total = float(w.sum())
    ca, cb = np.ptp(a, axis=2), np.ptp(b, axis=2)
    weight = np.minimum(ca, cb)
    hw = w * np.where(weight >= 12, weight, 0.)
    hue = None
    if hw.sum() > 0:
        def angle(rgb):
            return cv2.cvtColor(rgb / 255, cv2.COLOR_RGB2HSV)[..., 0]
        # Absolute shortest arc per region: opposite shifts must not cancel.
        arc = np.abs((angle(b) - angle(a) + 180) % 360 - 180)
        hue = float(np.average(arc, weights=hw))
    chroma = float(np.average(np.abs(cb-ca),weights=w)) if total else None
    def luma(img):
        y = cv2.cvtColor(img[..., :3], cv2.COLOR_RGB2GRAY)
        alpha = img[..., 3]
        return float(np.average(y, weights=alpha)) if alpha.sum() else 0.
    before, after = luma(ref), luma(out)
    delta = after - before
    issues = []
    if not total:
        issues.append("no-overlap")
    # Compare to the threshold at the same precision used for decisions.
    if round(abs(delta), 4) > COLOR_LIMITS["luma"]:
        issues.append("darkening" if delta < 0 else "brightening")
    if hue is not None and round(hue, 4) > COLOR_LIMITS["hue"]:
        issues.append("hue-shift")
    if chroma is not None and round(chroma, 4) > COLOR_LIMITS["chroma"]:
        issues.append("chroma-shift")
    return dict(originalLuma=before, finalLuma=after, lumaDelta=delta,
                hueError=hue, chromaError=chroma, colorLimits=dict(COLOR_LIMITS),
                colorIssues=issues)


def color_label(m):
    hue = "无可比较彩色区" if m["hueError"] is None else f'{m["hueError"]:.1f}°'
    chroma = "无重叠" if m["chromaError"] is None else f'{m["chromaError"]:.1f}'
    return (f'色相偏移 {hue} · 亮度 {m["originalLuma"]:.1f} → {m["finalLuma"]:.1f} '
            f'({m["lumaDelta"]:+.1f}) · 色度差 {chroma}')


def fidelity(source, final):
    """Screen large tone shifts and abrupt direction changes on 4x diagonal silhouettes."""
    rgba = np.asarray(final.convert("RGBA"))
    alpha = rgba[..., 3].astype("float32") / 255
    color = color_shift(source, rgba)

    def grad(scale):
        a = cv2.GaussianBlur(alpha, (0, 0), scale)
        x, y = (cv2.Sobel(a, -1, k, 1-k) / 8 for k in (1, 0))
        return x, y, np.hypot(x, y)
    # Exclude corners, thin isolated fragments and horizontal/vertical segments.
    x, y, n = grad(2.5)
    u, v, m = grad(.65)
    mask = (n > .135) & (m > .23) & (abs(x) > .05) & (abs(y) > .05)
    diff = abs((x*v-y*u)[mask]) / (n*m)[mask]
    roughness = float(diff.mean()) if diff.size else 0.
    issues = list(color["colorIssues"])
    if diff.size >= 80 and roughness > .10:
        issues.append("jaggies")
    return dict(**color, diagonalSamples=int(diff.size),
                edgeDirectionError=roughness, issues=issues)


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
    # Provisional screen for textured surfaces only. Preserve smooth/plain assets.
    if desc.lower() in SURFACES and measures["paint"]["texture"] < 0.40:
        if "texture" not in problems:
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
    measures["fidelity"] = fidelity(source, final)
    problems = measures["fidelity"]["issues"] + problems
    measures["issues"] = problems
    return measures


def correction(material, reason):
    goals = {
        "brightening": "restore the deeper original tones, preserve local highlights and grain",
        "hue-shift": "match the original local hues on every face, retain fine texture",
        "chroma-shift": "restore original color intensity and neutral areas without tint",
        "no-overlap": "align the object with the original silhouette and placement",
        "darkening": "restore the original surface brightness and hue across broad faces, keep local texture",
        "jaggies": "continuous anti-aliased curved rims and diagonal edges, preserve junctions and openings",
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
