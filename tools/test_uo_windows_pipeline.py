"""Regression tests for Windows-only source reading and separate VLM advice."""

import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image, ImageDraw
from uo_detail_check import fidelity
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

    def test_edge_and_tone(self):
        source = Image.new("RGBA", (50, 50))
        ImageDraw.Draw(source).ellipse((3, 3, 46, 46), fill="#c49663")
        alias = source.resize((200, 200), Image.Resampling.NEAREST)
        dark = Image.new("RGBA", alias.size, "#302020")
        dark.putalpha(alias.getchannel("A"))
        self.assertIn("darkening", fidelity(source, dark)["issues"])
        self.assertIn("jaggies", fidelity(source, alias)["issues"])
        smooth = Image.new("RGBA", (800, 800))
        ImageDraw.Draw(smooth).ellipse((48, 48, 751, 751), fill="#c49663")
        self.assertFalse(fidelity(source, smooth.resize(alias.size))["issues"])

    @patch("uo_semantic.panel", return_value=b"image")
    def test_separate_repair(self, _panel):
        j = object.__new__(vlm.Judge)
        verdict = {
            "identity": "mismatch",
            "structure": "match",
            "material": "match",
            "color": "match",
            "contour": "match",
            "evidence": "wrong item",
        }
        j.infer = Mock(
            side_effect=[
                {"family": "木架", "observation": "wood"},
                verdict,
                {"repair": "Restore the cloth pillow seams."},
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "example.png"
            Image.new("RGBA", (32, 32), "brown").save(f)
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
