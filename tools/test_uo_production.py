"""Exercise the production entry without contacting either model."""

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import uo_production as prod
from PIL import Image
from uo_sheets import compact, read, save


class ProductionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ids = [f"{i:04X}" for i in range(11)]
        self.flag = {"issue": "detail", "reason": "图案缺失"}

    def fixture(self, root, ids, color):
        folder = root / "sprites"
        for sub in ("input", "4x"):
            (folder / sub).mkdir(parents=True, exist_ok=True)
        checks = {}
        for code in ids:
            Image.new("RGBA", (3, 4), "blue").save(folder / "input" / (code + ".png"))
            path = folder / "4x" / (code + ".png")
            Image.new("RGBA", (12, 16), color).save(path)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            channels = {}
            for name in ("ao", "roughness", "normal", "faces"):
                (folder / "4x" / f"{code}-{name}.png").write_bytes(path.read_bytes())
                channels[name] = digest
            checks[code] = {"sha256": digest, "warnings": [], "channels": channels}
        save(
            folder / "input/metadata.json",
            {c: {"name": "tarot", "sourceSize": [3, 4]} for c in ids},
        )
        save(
            folder / "report.json",
            {"ids": ids, "checks": checks, "errors": {}, "groups": {}},
        )
        save(folder / "windows-extraction.json", {"snapshot": "v1"})
        save(root / "status.json", {"ids": ids, "stage": "ready", "registered": False})
        sem = root / "sprites-semantic-windows-v3"
        sem.mkdir(exist_ok=True)
        save(sem / "report.json", {"groups": {}, "items": {}})

    def test_split(self):
        self.fixture(self.root, self.ids, "red")
        sheets = read(compact(self.root, self.root / "out") / "index.json")["sheets"]
        self.assertEqual([len(g["ids"]) for g in sheets], [10, 1])

    def test_group_and_uncertain(self):
        report = {"ids": self.ids, "groups": {"group": {"pieces": self.ids[:2]}}}
        task = prod.plan(
            report,
            {"0001": self.flag, "0002": {"issue": "uncertain", "reason": "模糊"}},
        )
        self.assertEqual(task["ids"], self.ids[:2])
        self.assertEqual(list(task["jobs"]), ["group"])
        with self.assertRaises(ValueError):
            prod.plan(report, {"FFFF": self.flag})

    @patch("uo_production.batch.inventory")
    @patch("uo_production.run_semantic", return_value=0)
    @patch("uo_production.batch.run")
    @patch("uo_astra_review.inspect_image")
    def test_ten_then_three(self, inspect, run, semantic, inventory):
        inventory.return_value = (None, None, {"ids": self.ids})
        self.fixture(self.root, self.ids[:10], "red")
        dst = self.root / "production"
        dst.mkdir()
        save(self.root / "production-flags.json", {"0000": self.flag})

        def generate(ids, base, rows, folder, offline, host):
            self.assertEqual(ids, self.ids[:3])
            self.assertEqual(host, "windows")
            self.fixture(folder.parent, ids, "green")
            return 0

        run.side_effect = generate

        def check(path, ids, receipt):
            flags = (
                {"0001": self.flag, "0002": self.flag}
                if len(ids) == 10
                else {"0001": self.flag}
            )
            return {
                "key": "mock",
                "flags": flags,
                "usage": {"input_tokens": 50, "output_tokens": 5},
            }

        inspect.side_effect = check
        prod.process(self.root, dst, None)
        self.assertEqual(
            [len(call.args[1]) for call in inspect.call_args_list], [10, 3]
        )
        self.assertEqual(run.call_count, 1)
        self.assertEqual(semantic.call_count, 1)
        result = read(dst / "result.json")
        self.assertEqual(result["astraOutstanding"], {"0001": self.flag})
        self.assertFalse(result["registered"])
        (self.root / "sprites/4x/0001-normal.png").write_bytes(b"bad")
        with self.assertRaises(ValueError):
            prod.process(self.root, dst, None)
        self.assertEqual(inspect.call_count, 2)

    @patch("uo_production.batch.inventory")
    @patch("uo_production.ensure_art_dir")
    @patch("uo_workstation.run")
    @patch("uo_astra_review.inspect_image")
    def test_id_file_without_flags(self, inspect, run, ensure, inventory):
        inventory.return_value = (None, None, {"ids": self.ids})

        def prepare(path):
            path.mkdir(exist_ok=True, parents=True)
            return path

        ensure.side_effect = prepare

        def local(ids, root, remote):
            self.assertTrue(remote)
            self.fixture(root, ids, "red")

        run.side_effect = local
        inspect.return_value = {
            "key": "mock",
            "flags": {},
            "usage": {"input_tokens": 100, "output_tokens": 10},
        }
        src = self.root / "ids.txt"
        src.write_text("\n".join(self.ids))
        with (
            patch.object(prod.batch, "OUT", self.root),
            patch("sys.argv", ["production", str(src), "--limit", "10"]),
        ):
            prod.main()
        run.assert_called_once()
        inspect.assert_called_once()
        result = read(next(self.root.glob("*/production/result.json")))
        self.assertEqual(result["requests"], 1)
        self.assertFalse(result["repairIds"])
