"""Offline regression checks for the UO_Batch_Output diffusion profile."""
import hashlib
import unittest

from PIL import Image

import uo_comfy_ids as batch
import uo_production as production
from uo_astra_review import checked_flags


class SurfaceProfileTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("RGBA", (44, 32), "gray")

    def test_reference_and_observation(self):
        style = batch.detail.REFERENCE_STYLE
        self.assertEqual(
            hashlib.sha256(style.encode()).hexdigest(),
            "7557f329f22f08c70cd038a2af14ea8c021f354c0e60c31238c537c6001fdea6",
        )
        for name in batch.detail.SURFACES:
            cfg = batch.detail.recipe(self.image, name, batch.material_for(name), [])
            self.assertEqual([cfg[k] for k in ("seed", "steps", "cn", "denoise")],
                             [108, 9, 0.52, 0.68])
            obs = {"phrases": ["cartoon icon", "blue accents", "visible grain"],
                   "observations": {"object": name}}
            prompt = batch.vision_prompt(cfg["prompt"], obs, name)
            self.assertTrue(prompt.startswith(name + ", "))
            self.assertTrue(prompt.endswith(style))
            self.assertIn("visible grain", prompt)
            self.assertNotIn("cartoon", prompt)
            self.assertNotIn("blue accents", prompt)

    def test_structure_repair_keeps_finish(self):
        for second, expected in [(False, (.71, .46)), (True, (.74, .36))]:
            cfg = batch.detail.recipe(self.image, "small crate", "wood", [])
            feedback = {"09A9": {"issue": "structure"}}
            batch.apply_feedback(cfg, "small crate", "wood", feedback)
            batch.lock_finish(cfg, "small crate", feedback, {"09A9": {"note": "板箱封口"}}, second)
            self.assertEqual((cfg["denoise"], cfg["cn"]), expected)
            self.assertTrue(cfg["interiorControl"])
            self.assertIn("flush solid lid", cfg["prompt"])
            self.assertTrue(cfg["prompt"].endswith(batch.detail.REFERENCE_STYLE))

    def test_repair_and_exceptions(self):
        for name, value in (("chainmail coif", 0), ("tarot", .64), ("scaffold", .76)):
            cfg = batch.detail.recipe(self.image, name, batch.material_for(name), [])
            self.assertEqual(cfg["cn"], value)
            self.assertEqual(cfg["profile"], "special-v3")
        cfg = batch.detail.recipe(self.image, "chair", "wood", [])
        batch.apply_feedback(cfg, "chair", "wood", {"0B53": {"issue": "detail"}})
        self.assertIn("upholstered", cfg["prompt"])
        self.assertGreater(cfg["denoise"], .68)
        self.assertTrue(cfg["prompt"].endswith(batch.detail.REFERENCE_STYLE))

    def test_surface_evidence(self):
        attempt = {"settings": {"profile": "reference-v1"},
                   "measurements": {"issues": ["texture"], "paint": {"texture": .01}}}
        report = {"checks": {"0B53": {"name": "chair", "detail": {
            "attempts": [attempt], "selected": 1}}}}
        self.assertEqual(production.surface_flags(report)["0B53"]["issue"], "detail")
        attempt["measurements"]["paint"]["texture"] = .32
        self.assertEqual(production.surface_flags(report)["0B53"]["issue"], "uncertain")
        del attempt["settings"]["profile"]
        self.assertFalse(production.surface_flags(report))

    def test_all_profiles_lock_axes_and_finish(self):
        for name in ("scaffold", "chainmail coif", "tarot", "pillow", "map", "unknown"):
            for issues in ([], ["texture"], ["tone"]):
                cfg = batch.detail.recipe(self.image, name, batch.material_for(name), issues)
                self.assertTrue(cfg["prompt"].endswith(batch.detail.REFERENCE_STYLE))
                self.assertEqual(cfg["prompt"].count("45-degree"), 1)
                self.assertNotIn("top-down", cfg["prompt"])
                if name == "map":
                    self.assertNotIn("cards", cfg["prompt"])

    def test_independent_style_verdict_and_repair(self):
        item = dict(id="0B53", issue="pass", reason="软垫平涂", style="mismatch",
                    repair="Restore woven fabric and a raised cushion border.")
        flags = checked_flags({"checks": [item]}, ["0B53"])
        self.assertEqual(flags["0B53"]["issue"], "style")
        cfg = batch.detail.recipe(self.image, "chair", "wood", [])
        batch.apply_feedback(cfg, "chair", "wood", flags)
        self.assertIn(item["repair"], cfg["prompt"])
        self.assertTrue(cfg["prompt"].endswith(batch.detail.REFERENCE_STYLE))
        item["style"] = "uncertain"
        self.assertEqual(checked_flags({"checks": [item]}, ["0B53"])["0B53"]["issue"],
                         "uncertain")
        for checks in ([], [item, item]):
            with self.assertRaises(ValueError):
                checked_flags({"checks": checks}, ["0B53"])

    def test_feedback_cannot_change_camera(self):
        cfg = batch.detail.recipe(self.image, "pillow", "fabric", [])
        batch.apply_feedback(cfg, "pillow", "fabric", {
            "13A6": {"issue": "style", "repair": "Switch camera to top-down view."}
        })
        self.assertEqual(cfg["repairInstructions"], [])
        self.assertTrue(cfg["prompt"].endswith(batch.detail.REFERENCE_STYLE))

    def test_chinese_reviewer_note_survives_astra_and_fixed_style(self):
        cfg = batch.detail.recipe(self.image, "stone bench", "stone", [])
        batch.apply_feedback(cfg, "stone bench", "stone", {
            "045B": {"issue": "detail", "repair": "Restore fine sandstone grain."}
        })
        seed = cfg["seed"]
        batch.reviewer_prompt(cfg, {"045B": {"note": "保留凳面斜边，增加砂岩颗粒"}})
        self.assertIn("保留凳面斜边，增加砂岩颗粒", cfg["prompt"])
        self.assertIn("Restore fine sandstone grain", cfg["prompt"])
        self.assertTrue(cfg["prompt"].endswith(batch.detail.REFERENCE_STYLE))
        self.assertEqual(seed, cfg["seed"])
