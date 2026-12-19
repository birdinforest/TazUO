"""Regression for the 0x13A6 observation. No inference or generation required."""

import unittest
from unittest.mock import Mock, patch

import uo_comfy_ids as batch
import uo_semantic as semantic
from PIL import Image


class MetadataPromptTest(unittest.TestCase):
    def test_pillow_identity_and_grayscale(self):
        judge = Mock()
        judge.describe.return_value = {
            "observations": {
                "object": "diamond-shaped object",
                "material": "metallic",
                "projection": "frontal, no obstruction",
            },
            "phrases": [
                "diamond-shaped object",
                "metallic",
                "central cross with four arms",
                "frontal, no obstruction",
                "smooth steel",
            ],
        }
        judge.appearance.return_value = {"tones": "neutral gray"}
        meta = {
            "13A6": {
                "name": "pillow",
                "tile": {"name": "pillow", "heightZ": 1, "flags": ["ArticleA"]},
                "placements": [[3008, 1009, 5, 2118, ["map"]]],
            }
        }
        with patch.object(
            batch.Image,
            "open",
            return_value=Image.new("RGBA", (2, 2), (90, 90, 90, 255)),
        ):
            obs = batch.observe_source(
                judge, "13A6", "original", ["13A6"], meta, "pillow"
            )
        self.assertIn("0x13A6 pillow", judge.describe.call_args.args[2])
        self.assertEqual(obs["materialPrior"], "fabric")
        self.assertEqual(obs["observations"]["material"], "metallic")
        self.assertEqual(obs["gameFacts"][0]["hues"], [2118])
        self.assertEqual(
            batch.vision_prompt("pillow, woven linen", obs, "pillow"),
            "pillow, neutral gray tones, woven linen",
        )

    def test_low_resolution_is_not_a_drawing_instruction(self):
        obs = {
            "phrases": ["colorful geometric patterns, blurred edges"],
            "observations": {"object": "cards"},
        }
        self.assertEqual(
            batch.vision_prompt("tarot, crisp borders", obs, "tarot"),
            "tarot, colorful geometric patterns, crisp borders",
        )

    def test_mismatched_inventory_name_stops_before_export(self):
        with (
            patch.object(
                batch,
                "original",
                return_value=(Image.new("RGBA", (1, 1), "white"), "digest"),
            ),
            self.assertRaisesRegex(ValueError, "disagree"),
        ):
            batch.prepare(
                None,
                {"13A6": {"name": "helmet"}},
                ["13A6"],
                None,
                {0x13A6: {"name": "pillow"}},
            )


class SemanticReviewTest(unittest.TestCase):
    def test_component_material_disagreement_stays_visible(self):
        item = {
            "blind": {"family": "不确定", "observation": "棕色金属框架结构"},
            "comparison": {
                "identity": "match",
                "structure": "match",
                "material": "match",
                "repair": "NONE",
            },
            "name": "scaffold",
        }
        semantic.reconcile(item, "scaffold", "wood", True)
        self.assertEqual(item["semantic"], "review")
        self.assertEqual(item["materialAlert"], "金属")
        self.assertIn("复拼", semantic.guidance(item))
        self.assertEqual(item["comparison"]["repair"], "NONE")

    def test_no_advice_for_matching_candidate(self):
        self.assertEqual(semantic.guidance({"semantic": "candidate"}), "")

    def test_name_conflict_blocks_review(self):
        with self.assertRaisesRegex(ValueError, "TileData name mismatch"):
            semantic.review_context(
                "pillow",
                ["13A6"],
                {"13A6": {"name": "pillow", "tile": {"name": "iron"}}},
                "fabric",
                False,
            )


if __name__ == "__main__":
    unittest.main()
