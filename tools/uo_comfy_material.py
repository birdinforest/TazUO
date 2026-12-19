"""ComfyUI custom node for aligned sprite outputs. Install in custom_nodes."""

import cv2
import numpy as np
import torch


def blur(x, s):
    return cv2.GaussianBlur(x, (0, 0), s, borderType=cv2.BORDER_REPLICATE)


def tensor(x):
    if x.ndim == 2:
        x = np.repeat(x[..., None], 3, axis=2)
    return torch.from_numpy(np.clip(x, 0, 1).astype(np.float32))[None]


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

    def compute(self, paint, upscaled, source, coverage, material):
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
        alpha[alpha < 0.025] = 0
        # Remove white contamination before edge mixing.
        a = np.maximum(prior[..., None], 0.15)
        rgb = np.clip((sr - 1 + a) / a, 0, 1)
        sr_weight = np.clip(prior * 1.2 - 0.25, 0, 0.85)[..., None]
        ref = base + (rgb - base) * sr_weight
        weight = (confidence * np.clip((prior - 0.45) * 1.9, 0, 1) * 0.86)[..., None]
        color = ref + (gen - ref) * weight
        # A white-matted SR estimate is not reliable on the coverage transition.
        # Limit excess light to the original straight RGB and nearby opaque paint.
        core = (prior >= 0.995).astype(np.float32)
        support = blur(core, 1.6)
        inner = blur(color * core[..., None], 1.6) / np.maximum(
            support[..., None], 1e-5
        )
        band = (alpha > 0) & (alpha < 1) & (support > 0.025)
        # Preserve pale paper edges, fine line work, and true specular details.
        pale = np.min(base, axis=2) > 0.79
        ref_edge = 0.72 * inner + 0.28 * base
        limit = np.where(pale[..., None], base, ref_edge) + 0.04
        excess = np.maximum(0, np.min(color - limit, axis=2))
        color = np.maximum(color - (excess * band)[..., None], 0)
        color[alpha == 0] = 0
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


NODE_CLASS_MAPPINGS = {"UOSpriteMaterial": UOSpriteMaterial}
