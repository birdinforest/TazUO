"""Install as custom_nodes/uo_local_review/__init__.py next to uo_semantic.py."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from .uo_extract import UOMulExtract
from .uo_semantic import Judge, read


def save_sprite(path, image, mask):
    if len(image) != 1 or len(mask) != 1:
        raise ValueError("Expected one sprite and one transparency mask")
    rgb = image[0, :, :, :3].detach().float().cpu().numpy()
    alpha = 1 - mask[0].detach().float().cpu().numpy()
    if rgb.shape[:2] != alpha.shape or max(rgb.shape[:2]) > 4096:
        raise ValueError("Invalid sprite size or mask")
    pixels = np.dstack([rgb, alpha])
    Image.fromarray(np.rint(np.clip(pixels, 0, 1) * 255).astype("uint8")).save(path)


class UOLocalSemantic:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "original": ("IMAGE",),
                "original_mask": ("MASK",),
                "candidate": ("IMAGE",),
                "candidate_mask": ("MASK",),
                "item_name": ("STRING", {"default": "rock"}),
                "component": ("BOOLEAN", {"default": False}),
            }
        }

    CATEGORY = "UO"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("verdict", "repair")
    FUNCTION = "audit"

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")

    def audit(
        self, original, original_mask, candidate, candidate_mask, item_name, component
    ):
        if not 0 < len(item_name) <= 128:
            raise ValueError("Invalid item name")
        with TemporaryDirectory(prefix="uo-judge-") as root:
            folder = Path(root)
            src, dst = folder / "original.png", folder / "candidate.png"
            save_sprite(src, original, original_mask)
            save_sprite(dst, candidate, candidate_mask)
            judge = Judge(folder)
            result = judge.compare("sprite", item_name, src, dst, component)
            report = {
                "model": judge.model,
                "ollama": judge.version,
                "result": result,
                "responses": {
                    k: read(folder / ("sprite-" + k + ".json"))
                    for k in ("blind", "compare", "edge", "repair")
                    if (folder / ("sprite-" + k + ".json")).exists()
                },
            }
            return {
                "ui": {"uo_review": [json.dumps(report, ensure_ascii=False)]},
                "result": (result["semantic"], result["comparison"]["repair"]),
            }


class UOLocalDescribe:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "original": ("IMAGE",),
                "original_mask": ("MASK",),
                "item_name": ("STRING", {"default": "rock"}),
                "base_prompt": ("STRING", {"default": "", "multiline": True}),
            }
        }

    CATEGORY = "UO"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("prompt",)
    FUNCTION = "describe"

    def describe(self, original, original_mask, item_name, base_prompt):
        if not 0 < len(item_name) <= 128:
            raise ValueError("Invalid item name")
        with TemporaryDirectory(prefix="uo-describe-") as root:
            folder = Path(root)
            src = folder / "original.png"
            save_sprite(src, original, original_mask)
            judge = Judge(folder)
            result = judge.describe("sprite", src, item_name)
            prompt = ", ".join([base_prompt.strip() or item_name, *result["phrases"]])
            report = {
                "model": judge.model,
                "ollama": judge.version,
                "result": result,
                "prompt": prompt,
                "responses": {"source": read(folder / "sprite-source.json")},
            }
            return {
                "ui": {"uo_review": [json.dumps(report, ensure_ascii=False)]},
                "result": (prompt,),
            }


NODE_CLASS_MAPPINGS = {
    "UOMulExtract": UOMulExtract,
    "UOLocalSemantic": UOLocalSemantic,
    "UOLocalDescribe": UOLocalDescribe,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "UOLocalSemantic": "UO · Local semantic review",
    "UOLocalDescribe": "UO · Describe original sprite",
}
