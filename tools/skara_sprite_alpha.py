"""Pick a sprite alpha from the source image instead of always using 4x nearest-neighbor.

Hard sources contain only 0 and 255. They are the native game sprites, so an integer
enlargement stays nearest-neighbor and the steps remain one source pixel.

Soft sources already have many alpha levels. They keep that coverage. A same-size
export copies it. A size change uses Lanczos, never a 128 threshold followed by
another nearest-neighbor enlargement.
"""
import numpy as np
from PIL import Image


def classify_alpha(alpha):
    levels = np.unique(alpha)
    if levels.size <= 2 and set(int(value) for value in levels).issubset({0, 255}):
        return "hard"
    return "soft"


def resolve_alpha(alpha, target_size):
    """Return uint8 coverage for target_size and a small record of the decision."""
    kind = classify_alpha(alpha)
    image = Image.fromarray(np.asarray(alpha, dtype=np.uint8), mode="L")
    if image.size == tuple(target_size):
        method = "identity"
        resolved = np.asarray(image, dtype=np.uint8)
    elif kind == "hard":
        method = "nearest"
        resolved = np.asarray(image.resize(target_size, Image.Resampling.NEAREST), dtype=np.uint8)
    else:
        method = "lanczos"
        resolved = np.asarray(image.resize(target_size, Image.Resampling.LANCZOS), dtype=np.uint8)
    return resolved, {
        "kind": kind,
        "method": method,
        "source_size": list(image.size),
        "target_size": list(target_size),
        "source_levels": int(np.unique(alpha).size),
        "resolved_levels": int(np.unique(resolved).size),
    }
