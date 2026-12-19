"""Regression tests for Windows-only source reading and separate VLM advice."""

import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import uo_extract
import uo_semantic as vlm


class WindowTests(unittest.TestCase):
    def test_map_and_server_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "staidx1.mul").write_bytes(struct.pack("<iii", 0, 14, 0))
            (base / "statics1.mul").write_bytes(
                struct.pack("<HBBbH", 0x13A6, 2, 3, -1, 2118)
                + struct.pack("<HBBbH", 0x13A6, 4, 3, -1, 0)
            )
            scope = {
                "mask": {"3": [[1, 3]]},
                "server": [["13A6", 2, 3, -1, 2118], ["12A7", 1, 3, 5, 0]],
            }
            self.assertEqual(
                uo_extract.placements(base, ["13A6", "12A7"], scope),
                {
                    "13A6": [[2, 3, -1, 2118, ["map", "server"]]],
                    "12A7": [[1, 3, 5, 0, ["server"]]],
                },
            )

    def test_reject_paths(self):
        with self.assertRaises(ValueError):
            uo_extract.extract(None, ["../file"], None)

    def test_preserve_raw_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            j = object.__new__(vlm.Judge)
            j.dest = Path(tmp)
            j.model = {"digest": "test"}
            j.version = "test"
            raw = '{"repair": "保留木纹"}'
            j.api = Mock(return_value={"response": raw, "done_reason": "stop"})
            self.assertEqual(
                j.infer("test", b"png", "test", {"repair": None}), json.loads(raw)
            )
            self.assertEqual(vlm.read(j.dest / "test.json")["rawResponse"], raw)

    @patch("uo_semantic.panel", return_value=b"image")
    def test_separate_repair(self, _panel):
        j = object.__new__(vlm.Judge)
        verdict = {
            "identity": "mismatch",
            "structure": "match",
            "material": "match",
            "evidence": "wrong item",
        }
        j.infer = Mock(
            side_effect=[
                {"family": "木架", "observation": "wood"},
                verdict,
                {"repair": "Restore the cloth pillow seams."},
            ]
        )
        f = Mock()
        f.read_bytes.return_value = b"image"
        result = j.compare("13A6", "pillow", f, f)
        self.assertEqual(result["semantic"], "revise")
        self.assertEqual(
            result["comparison"]["repair"], "Restore the cloth pillow seams."
        )
        self.assertNotIn("repair", verdict)
        self.assertNotIn("repair", j.infer.call_args_list[1].args[-1])
        self.assertEqual(j.infer.call_args_list[2].args[-1], {"repair": None})


if __name__ == "__main__":
    unittest.main()
