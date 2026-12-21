"""Rejected sprite routing without a live diffusion job."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image

import uo_comfy_ids as batch
import uo_reference_edit as edit


def review(note, revision="pinned"):
    return {"1420": {"note": note, "revision": revision, "at": "2026-12-20"}}


class ReworkRoute(unittest.TestCase):
    def test_defect_class(self):
        for note, route in [
            ("描边过重，破坏了整体构造", "edge"), ("锯齿", "edge"),
            ("颜色偏暗", "color"), ("木纹缺乏层次", "material"),
            ("桶的结构不对", "full"), ("拼接有问题", "full"),
            ("是一头羊侧躺", "full"), ("", "full"), ("不确定", "full"),
        ]:
            self.assertEqual(edit.rework_route(review(note)), route)
        self.assertEqual(edit.rework_route(review("材质"), {"1420": {"issue": "structure"}}), "full")
        self.assertEqual(edit.rework_route(review("白边"), second=True), "full")

    def test_edge_mask_covers_fringe_and_surface_patch_stays_inside(self):
        a = np.zeros((64, 64), np.uint8)
        a[8:40, 8:40] = 255
        edge = edit.region(a, "string", None, review("描边太重"))
        self.assertTrue(edge[7, 20] and edge[8, 20] and edge[20, 20])
        self.assertFalse(edge[0, 20])
        material = edit.region(a, "string", {"1420": {"region": [0, 0, 50, 100]}}, review("材质"))
        self.assertFalse(material[8, 20] or material[20, 38])
        self.assertTrue(material[20, 20])

    def test_rejected_seed_depends_on_round_attempt_and_revision(self):
        def seed(revision="a", second=False, attempt="attempt-1"):
            settings = {"prompt": "wood", "seed": 3211}
            edit.rework_settings(settings, review("", revision), None, second, attempt)
            return settings["seed"]
        self.assertEqual(seed(), seed())
        self.assertEqual(len({3211, seed(), seed("b"), seed(second=True), seed(attempt="attempt-2")}), 5)

    def test_new_master_without_rejected_latent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            job = root / "sprites/jobs/1420"
            job.mkdir(parents=True)
            (job.parents[1] / "visual-edit.json").write_text(json.dumps({"version": edit.VERSION}))
            settings = {"prompt": batch.detail.REFERENCE_STYLE, "seed": 3211}
            feedback = {"1420": {"issue": "structure", "repair": "Separate curved handle from the rim"}}
            notes = review("桶的结构不对")
            batch.apply_feedback(settings, "bucket", "wood", feedback)
            batch.reviewer_prompt(settings, notes)
            with patch.object(edit, "prior_job", side_effect=AssertionError):
                edit.prepare(root, job, None, "bucket", settings, feedback, notes, job / "attempt-1")
            self.assertEqual(settings["visualEdit"]["route"], "full")
            api = Mock()
            api.return_value.json.return_value = {"name": "test.png"}
            graph = {"17": {"class_type": "VAEDecode"}}
            edit.graph(graph, settings, job, root, api)
            self.assertNotIn("72", graph)
            prompt = graph["56"]["inputs"]["text"]
            self.assertIn("Separate curved handle", prompt)
            self.assertIn("桶的结构不对", prompt)
            self.assertTrue(prompt.endswith(batch.detail.REFERENCE_STYLE))
            batch.reviewer_prompt(settings, review(""))
            self.assertIn("original game sprite", settings["prompt"])
