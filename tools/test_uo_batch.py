"""Check reproducibility, retry limits, and benchmark scoring without paid calls."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from uo_astra_review import validate
from uo_benchmark import counts, score
from uo_workstation import plan_retries


class BatchTests(unittest.TestCase):
    def test_usage_includes_cached_and_reasoning_once(self):
        row = {
            "ids": ["12B1"],
            "flags": {},
            "usage": {
                "input_tokens": 450,
                "cached_input_tokens": 370,
                "output_tokens": 50,
                "reasoning_output_tokens": 20,
            },
        }
        res = counts([row])
        self.assertEqual(res["total"], 500)
        self.assertEqual(res["uncachedInputs"], 80)
        self.assertEqual(res["unflagged"], ["12B1"])
        score(res, None)
        self.assertNotIn("missRate", res)

    def test_unknown_is_not_a_confirmed_detection(self):
        r = {
            "flags": {"12A7": {"issue": "uncertain"}, "12A9": {"issue": "identity"}},
            "unflagged": ["12AA"],
        }
        score(r, ["12A7", "12A9", "12AA"])
        self.assertAlmostEqual(r["missRate"], 2 / 3)
        self.assertAlmostEqual(r["noAlertRate"], 1 / 3)

    def test_reject_invented_id_and_duplicate_id(self):
        f = {"id": "12A7", "issue": "structure", "reason": "计数"}
        for flags, ids in [([f], ["12AA"]), ([f, f], ["12A7"])]:
            with self.assertRaises(ValueError):
                validate({"flags": flags}, ids)

    def test_retry_only_whole_group_and_cap_at_three(self):
        group = {
            "semantic": "revise",
            "comparison": {
                "identity": "match",
                "structure": "mismatch",
                "material": "match",
            },
        }
        report = {
            "groups": {"scaffold": group},
            "items": {
                "12B1": dict(group, group="scaffold"),
                "1368": {"semantic": "review"},
            },
        }
        with (
            tempfile.TemporaryDirectory() as t,
            patch("uo_workstation.batch.read") as read,
        ):
            read.return_value = {"attempts": [{}, {}]}
            self.assertEqual(
                plan_retries(Path(t), report),
                {"scaffold": {"reason": "structure", "attempt": 3}},
            )
            read.return_value = {"attempts": [{}, {}, {}]}
            self.assertEqual(plan_retries(Path(t), report), {})


if __name__ == "__main__":
    unittest.main()
