"""ComfyUI custom node for aligned sprite outputs. Install in custom_nodes."""

import cv2
import numpy as np


def blur(x, s):
    return cv2.GaussianBlur(x, (0, 0), s, borderType=cv2.BORDER_REPLICATE)


def tensor(x):
    import torch

    if x.ndim == 2:
        x = np.repeat(x[..., None], 3, axis=2)
    return torch.from_numpy(np.clip(x, 0, 1).astype(np.float32))[None]


def finish_rgb(base, sr, gen, confidence, alpha):
    """Decontaminate the matte without replacing drawn contours with native pixels."""
    # Cubic coverage can dip below 1 several pixels inside an oblique edge.
    # Use continuous support rather than treating every such dip as an outline.
    support = blur(alpha, 1.25)
    blend = np.clip((support - 0.45) / 0.48, 0, 1)
    anchor = base + (sr - base) * 0.85
    paint = anchor + (gen - anchor) * (0.94 * confidence[..., None])
    # Detect common-channel white lift, preserving dark painted contours.
    # Fall back to the closest clean tone only where the studio matte dominates.
    nearby = cv2.erode(gen, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    edge = np.minimum(base, nearby + 0.025)
    pale = np.clip((base.min(axis=2) - 0.62) / 0.18, 0, 1)
    edge += (base - edge) * pale[..., None]
    lift = (gen - edge).min(axis=2)
    matte = np.clip((lift - 0.015) / 0.12, 0, 1)
    matte = np.maximum(matte, 1 - confidence)
    rim = gen + (edge - gen) * matte[..., None]
    color = rim + (paint - rim) * blend[..., None]
    # Fade out the bound smoothly. A hard switch at alpha=1 imprints a
    # dotted line on diagonal bevels. When the observed value exactly fits
    # native foreground over white, recover that foreground directly.
    transition = np.clip((support - 0.60) / 0.32, 0, 1)
    transition *= transition * (3 - 2 * transition)
    expected = 1 - (1 - base) * alpha[..., None]
    residual = np.max(np.abs(gen - expected), axis=2)
    match = np.clip(1 - residual / 0.045, 0, 1) * np.clip((1 - alpha) * 12, 0, 1)
    color += (base - color) * match[..., None]
    color -= np.maximum(0, color - base) * (1 - transition[..., None])
    color[alpha == 0] = 0

    # Normalized, bounded luminance detail. No sampling transparent black into
    # highlights, no per-channel sharpening and no new light/dark extrema.
    y = color @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    low = blur(y * alpha, 1.1) / np.maximum(blur(alpha, 1.1), 1e-6)
    delta = np.clip((y - low) * 0.85, -0.045, 0.045)
    kernel = np.ones((3, 3), np.uint8)
    delta = np.clip(delta, cv2.erode(y, kernel) - y, cv2.dilate(y, kernel) - y)
    delta = np.clip(delta, -color.min(axis=2), 1 - color.max(axis=2))
    color += (delta * np.clip((support - 0.62) / 0.33, 0, 1) * (1 - match))[..., None]
    return color


class UOSpriteMaterial:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "paint": ("IMAGE",),
                "upscaled": ("IMAGE",),
                "source": ("IMAGE",),
                "coverage": ("MASK",),
                "material": (
                    ["stone", "wood", "detail", "metal", "water", "paper", "fabric"],
                ),
            }
        }

    RETURN_TYPES = ("IMAGE",) * 5
    RETURN_NAMES = ("albedo_rgba", "normal", "roughness", "ao", "faces")
    FUNCTION = "compute"
    CATEGORY = "UO"

    def compute(self, paint, upscaled, source, coverage, material, profile="standard"):
        def arr(t):
            return t[0].detach().float().cpu().numpy()

        src = arr(source)
        h, w = src.shape[:2]
        size = (w * 4, h * 4)
        native = arr(coverage)
        if native.shape != (h, w):
            raise ValueError("Source coverage and sprite dimensions disagree")

        def resize(a, method=cv2.INTER_CUBIC):
            return cv2.resize(a, size, interpolation=method)

        # A soft projected prior limits diffusion drift. Keep the SR branch
        # where the painted pass has collapsed into the studio background.
        prior = np.clip(resize(native), 0, 1)
        base = resize(src * native[..., None], cv2.INTER_LINEAR) / np.maximum(
            resize(native, cv2.INTER_LINEAR)[..., None], 0.001
        )
        sr = resize(arr(upscaled), cv2.INTER_AREA)
        gen = resize(arr(paint), cv2.INTER_AREA)
        contrast = np.max(1 - gen, axis=2)
        confidence = np.clip((contrast - 0.035) / 0.13, 0, 1)
        edge = 4 * prior * (1 - prior)
        alpha = np.clip(prior + edge * (confidence - 0.5) * 0.16, 0, 1)
        if profile == "barrel":
            alpha = rounded_coverage(native)
        alpha[alpha < 0.025] = 0
        color = finish_rgb(base, sr, gen, confidence, alpha)
        if profile in ("palette", "barrel"):
            color = restore_palette(color, src, native, alpha)
        visible = alpha > 0
        y = color @ np.array([0.2126, 0.7152, 0.0722], np.float32)

        def mean(img, s):
            return blur(img * alpha, s) / np.maximum(blur(alpha, s), 1e-5)

        fine = mean(y, 0.8)
        mid = mean(y, 2.6)
        coarse = mean(y, 7)
        micro = fine - mid
        relief = 0.85 * micro + 0.38 * (mid - coarse)
        # Smooth projected bevel, normalized local texture, no gradient to black.
        depth = cv2.distanceTransform((alpha > 0.5).astype("uint8"), cv2.DIST_L2, 5)
        height = mean(relief, 0.8) * 2.8 + 0.48 * np.tanh(depth / 4)
        dx = cv2.Sobel(height, cv2.CV_32F, 1, 0, scale=0.125)
        dy = cv2.Sobel(height, cv2.CV_32F, 0, 1, scale=0.125)
        normal = np.stack([-dx, -dy, np.ones_like(y)], -1)
        normal = normal / np.linalg.norm(normal, axis=2, keepdims=True) * 0.5 + 0.5
        normal[~visible] = [128 / 255, 128 / 255, 1]
        rough_base = {
            "stone": 0.70,
            "wood": 0.76,
            "metal": 0.38,
            "water": 0.18,
            "paper": 0.79,
            "fabric": 0.87,
            "detail": 0.64,
        }[material]
        rough = rough_base + 0.44 * mean(abs(micro), 1.6) - 0.24 * micro
        ao = 1 - np.clip(
            (mean(height, 2) - height) * 0.55 + (mean(height, 6) - height) * 0.22,
            0,
            0.55,
        )
        rough[~visible] = ao[~visible] = 1
        # Faces is an engine index, not a tangent normal.
        faces = visible.astype("float32") * (85 / 255)
        return tuple(
            tensor(x) for x in (np.dstack((color, alpha)), normal, rough, ao, faces)
        )


def rounded_coverage(native):
    """Subpixel contour for solid round props. Do not apply to seams or cutouts."""
    h, w = native.shape
    high = cv2.resize(native, (w*4,h*4), interpolation=cv2.INTER_LINEAR)
    # A continuous level set cancels one-source-pixel steps. Preserve area.
    field = cv2.GaussianBlur(high, (0,0), 4.2, borderType=cv2.BORDER_CONSTANT)
    lo, hi = .38, .62
    for _ in range(12):
        mid = (lo+hi)/2
        a = np.clip(.5 + (field-mid)*7.5, 0, 1)
        if a.sum() > native.sum()*16:
            lo = mid
        else:
            hi = mid
    return a


def restore_palette(color, src, native, alpha):
    """Transfer only low frequencies, retaining the paint's high-frequency relief."""
    size = (color.shape[1],color.shape[0])
    # Shared visible support. Never average the white studio background.
    weight = cv2.resize(native, size, interpolation=cv2.INTER_LINEAR)
    base = cv2.resize(src*native[...,None], size, interpolation=cv2.INTER_LINEAR)
    base /= np.maximum(weight[...,None],.001)
    mask = weight*alpha
    diff = (base-color)*mask[...,None]
    def correction(radius):
        return blur(diff,radius)/np.maximum(blur(mask,radius)[...,None],.001)
    shift = .68*correction(7) + .32*correction(16)
    # Avoid adding an opaque outline to a cutout, preserve deep contact shadows.
    mix = np.clip((blur(alpha,1.25)-.595)/.28,0,1)*alpha
    shift = np.clip(shift,-.36,.46)*mix[...,None]
    return np.clip(color+shift,0,1)


class RoundGuide:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{"source":("IMAGE",), "coverage":("MASK",),"upscaled":("IMAGE",)}}

    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "compute"
    CATEGORY = "UO"

    def compute(self,source,coverage,upscaled):
        native = coverage[0].cpu().numpy()
        src = source[0].cpu().numpy()
        a = rounded_coverage(native)
        size = (a.shape[1],a.shape[0])
        weight = cv2.resize(native, size)
        base = blur(cv2.resize(src*native[...,None],size),3)/np.maximum(blur(weight,3)[...,None],.001)
        sr = cv2.resize(upscaled[0].cpu().numpy(),size)
        inner = np.clip((blur(weight,3)-.68)/.30,0,1)
        guide = base + (sr-base)*inner[...,None]
        return (tensor(1+(guide-1)*a[...,None]),)


class PaletteMaterial(UOSpriteMaterial):
    @classmethod
    def INPUT_TYPES(cls):
        fields = super().INPUT_TYPES()
        fields["required"]["profile"] = (["standard","palette","barrel"],)
        return fields


NODE_CLASS_MAPPINGS = {"UOSpriteMaterial": UOSpriteMaterial, "UOSpriteMaterialCleanV4": UOSpriteMaterial,
                       "UOSpriteMaterialPaletteV5": PaletteMaterial, "UORoundGuide": RoundGuide}
