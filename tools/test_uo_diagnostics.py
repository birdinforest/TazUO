"""Agent diagnostics must remain read-only and include the whole assembly."""

import tempfile
import unittest
from pathlib import Path

from uo_comfy_ids import write
from uo_diagnostics import diagnose


class DiagnosticsTests(unittest.TestCase):
    def test_active_assembly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key = "12B1-12B2"
            source = "batch-0001/units/" + key
            unit = {
                "ids": ["12B1", "12B2"],
                "category": "wood-assembly",
                "wave": 1,
                "source": source,
            }
            write(
                root / "queue.json",
                {"units": {key: unit}, "blocked": {}, "summary": {"paused": "timeout"}},
            )
            attempt = root / source / "sprites/jobs/scaffold-12B1-12B2/attempt-1"
            attempt.mkdir(parents=True)
            write(attempt / "receipt.json", {"prompt_id": "job-42"})
            before = list(root.rglob("*"))
            report = diagnose(root, "0x12b2")
            self.assertEqual(report["jobs"][0]["prompt_id"], "job-42")
            self.assertEqual(report["paused"], "timeout")
            self.assertEqual(before, list(root.rglob("*")))
            with self.assertRaises(ValueError):
                diagnose(root, "ABCD")
