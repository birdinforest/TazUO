"""Validate reference wiring, regional isolation, and group coordinate mappings."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
import numpy as np
from PIL import Image
import uo_reference_edit as edit


class ReferenceEditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.info = dict(
            references=edit.read(edit.SAMPLES / "workflow.json")["references"]
        )
        self.settings = dict(visualEdit=self.info, prompt="wood", seed=73)
        self.upload = Mock()
        self.upload.return_value.json.return_value = {"name": "test.png"}

    def test_style_reference_chain(self):
        graph = {"17": {"class_type": "VAEDecode"}}
        edit.graph(graph, self.settings, self.base, self.base, self.upload)
        self.assertEqual(self.upload.call_count, 4)
        key = graph["77"]["inputs"]["positive"][0]
        for number in (71, 68, 65, 62, 59):
            self.assertEqual(key, str(number))
            self.assertEqual(graph[key]["class_type"], "ReferenceLatent")
            key = graph[key]["inputs"]["conditioning"][0]
        self.assertEqual(key, "56")
        self.assertEqual(graph["54"]["inputs"]["unet_name"], edit.MODEL)

    def test_strength_trial_keeps_four_evaluations(self):
        for steps in (8, 6, 5, 4):
            self.info.update(directInput="realesrgan", scheduleSteps=steps)
            graph = {"8": {"inputs": {"image": ["7", 0]}}, "16": {}, "17": {}}
            edit.graph(graph, self.settings, self.base, self.base, self.upload)
            self.assertNotIn("16", graph)
            self.assertEqual(graph["58"]["inputs"]["pixels"], ["8", 0])
            self.assertEqual(graph["75"]["inputs"]["steps"], steps)
            self.assertEqual(
                graph.get("76", {}).get("inputs", {}).get("step", 0), steps - 4
            )
            self.assertEqual(
                graph["77"]["inputs"]["sigmas"], ["75", 0] if steps == 4 else ["76", 1]
            )

    def test_patch_wiring_and_pixel_guard(self):
        prior = self.base / "prior"
        prior.mkdir()
        self.info.update(previous="prior", priorHashes={})
        Image.new("RGB", (64, 64)).save(prior / "master.png")
        m = np.zeros((16, 16), np.uint8)
        m[4:10, 3:9] = 255
        Image.fromarray(m).save(self.base / "region.png")
        for k, mode in zip(edit.MAPS, ["RGBA", "RGB", "L", "L", "L"]):
            name = k + ".png"
            Image.new(mode, (16, 16), 0).save(prior / name)
            self.info["priorHashes"][k] = edit.sha(prior / name)
            Image.new(mode, (16, 16), 128).save(self.base / name)
        g = {"17": {}, "16": {}}
        edit.graph(g, self.settings, self.base, self.base, self.upload)
        self.assertNotIn("16", g)
        self.assertEqual(g["77"]["inputs"]["latent_image"], ["72", 0])
        self.assertEqual(g["72"]["inputs"]["mask"], g["17"]["inputs"]["mask"])
        edit.protect(self.base, self.info, self.base)
        for k in edit.MAPS:
            a = np.asarray(Image.open(self.base / (k + ".png")))
            self.assertFalse(a[m == 0].any())
            self.assertTrue(a[m > 0].any())

    def test_region(self):
        a = np.full((80, 80), 255, np.uint8)
        m = edit.region(a, "small crate", None, {"09A9": {"note": "框架"}})
        self.assertFalse(m[5, 40])
        self.assertTrue(m[70, 40])
        with self.assertRaises(ValueError):
            edit.region(a, "chair", {"c": {"region": [90, 70, 10, 30]}}, None)

    def test_assembly_local_coordinates(self):
        alpha = np.full((32, 64), 255, np.uint8)
        Image.new("RGBA", (8, 8), "red").save(self.base / "0001.png")
        assembly = {"items": {"0001": {"canvasPosition": [8, 0]}}}
        m = edit.edit_mask(
            alpha,
            "wood",
            {"0001": {"region": [0, 0, 50, 100]}},
            None,
            assembly,
            [0, 0, 16, 8],
            self.base,
        )
        self.assertTrue(m[:, 32:48].any())
        self.assertFalse(m[:, :32].any())
        self.assertFalse(m[:, 48:].any())
