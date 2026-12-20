"""Exercise both decisions with an isolated client pack, never the live registry."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import uo_pc15 as pc
import hd_static_queue as reg


class PC15Review(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = self.root = Path(tmp.name)
        pack = root / "SkaraHD"
        pack.mkdir()
        (root / "sources").mkdir()
        paths = {
            name: root / getattr(reg, name).name
            for name in (
                "SKARA_PY",
                "PENDING_JSON",
                "REGISTRY_JSON",
                "REVIEW_JSON",
                "SHELVED_JSON",
                "PENDING_MD",
                "REGISTRY_MD",
                "SHELVED_MD",
                "CATALOG",
            )
        }
        paths.update(
            ROOT=root,
            SKARA_DIR=pack,
            SOURCE_DIR=root / "sources",
            MANIFEST=pack / "manifest.json",
            WORLD_MANIFEST=pack / "world-statics.json",
        )
        self.enterContext(patch.multiple(reg, **paths))
        self.enterContext(patch.object(pc, "OUT", root))
        self.enterContext(patch.object(reg, "load_catalog", return_value={}))
        reg.SKARA_PY.write_text("authored_statics = {\n}\n")
        pc.write(reg.MANIFEST, {"version": 1, "tiles": []})
        pc.write(reg.REVIEW_JSON, {"items": []})
        folder = root / "sprites"
        (folder / "input").mkdir(parents=True)
        (folder / "4x").mkdir()
        pc.write(
            folder / "input/metadata.json",
            {"045B": {"sourceSize": [4, 4], "name": "stone bench"}},
        )
        Image.new("RGBA", (4, 4), "gray").save(folder / "input/045B.png")
        row = {"material": "stone", "warnings": [], "channels": {}}
        for role in pc.CHANNELS:
            file = (
                folder
                / "4x"
                / ("045B.png" if role == "albedo" else "045B-" + role + ".png")
            )
            mode = {"albedo": "RGBA", "normal": "RGB"}.get(role, "L")
            Image.new(mode, (16, 16), 85 if mode == "L" else "gray").save(file)
            if role == "albedo":
                row["sha256"] = pc.digest(file.read_bytes())
            else:
                row["channels"][role] = pc.digest(file.read_bytes())
        pc.write(folder / "report.json", {"checks": {"045B": row}})
        revision = pc.candidate(root, "045B", {})[3]
        self.record = dict(
            root=str(root), items={"045B": dict(folder=".", revision=revision)}
        )
        self.decision = dict(status="approved", revision=revision)

    def test_approve_once(self):
        for _ in range(2):
            pc.apply(self.record, "045B", self.decision)
        self.assertIn(0x045B, reg.load_authored())
        self.assertEqual(len(reg.load_manifest_statics()), 1)
        self.assertEqual(reg.load_manifest_statics()[0]["albedo"], "045B-albedo.png")
        self.assertEqual(len(list(reg.SKARA_DIR.glob("*.png"))), 5)

    def test_sync_revisits_fully_decided_projects(self):
        pid = "uo-hd-test"
        path = self.root / (pid + ".json")
        pc.write(path, self.record)
        row = dict(self.decision, at="1")
        receipts = []
        def exchange(payload):
            if payload[pid]:
                receipts.append(payload[pid]["045B"]["decisionAt"])
            return {pid: {"045B": row.copy()}}
        with patch.object(pc, "LOCAL", self.root), patch.object(pc, "exchange", exchange):
            pc.sync()
            self.assertIn(0x045B, reg.load_authored())
            row.update(status="refused", at="2", history=[row.copy()])
            pc.sync()
            self.assertNotIn(0x045B, reg.load_authored())
            row.update(status="approved", at="3")
            pc.sync()
            pc.sync()
            self.assertIn(0x045B, reg.load_authored())
            self.assertEqual(receipts, ["1","2","3"])

    def test_sample_reminder(self):
        self.assertIn("样图库缺少 stone bench", pc.apply(self.record, "045B", self.decision))
        self.assertEqual("", pc.sample_reminder("Sword", "1001"))
        self.assertEqual("", pc.sample_reminder("lever", "1002"))
        self.assertNotIn("样图库", pc.apply(self.record,"045B",dict(self.decision,status="refused")))
        folder = self.root / "Stone_Bench"
        folder.mkdir()
        Image.new("RGBA", (4,4), "red").save(folder / "045B.png")
        self.assertIn("stone bench", pc.sample_kinds(self.root))
        with patch.object(pc, "sample_kinds", return_value={"stone bench"}):
            self.assertNotIn("样图库",pc.apply(self.record, "045B", self.decision))

    def test_reject_or_changed(self):
        pc.apply(self.record, "045B", dict(self.decision, status="refused"))
        with self.assertRaises(ValueError):
            pc.apply(self.record, "045B", dict(self.decision, revision="stale"))
        (self.root / "sprites/4x/045B-ao.png").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            pc.apply(self.record, "045B", self.decision)
        self.assertFalse(reg.WORLD_MANIFEST.exists())

    def test_multiround_report_index(self):
        trials = [{"folder": name} for name in ("initial", "repair", "repair-2")]
        unit = dict(ids=["045B"], trials=trials, quarantined=True)
        pc.write(self.root / "queue.json", dict(units={"045B": unit}))
        for t in trials:
            folder = self.root / t["folder"] / "sprites"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "review.html").write_text("ok")
        rows = [("045B", self.root / "initial", self.root / "repair", {}, {})]
        with patch.object(pc, "files_for", return_value=rows), patch.object(
            pc, "candidate", return_value=({}, {}, {}, "revision", [])
        ), patch.object(pc, "generation_info", return_value={}):
            _, files, record = pc.build(self.root)
        self.assertEqual(record["pages"], 3)
        self.assertIn(b"repair-2", files[".reports/index.html"])
        self.assertIn("质量隔离", files["statics/045B/meta.json"].decode())

    def test_self_contained_reports(self):
        files = {}
        (self.root / "review.html").write_text('<img src="sprites/input/045B.png">')
        self.assertEqual(pc.reports(self.root, "run/", files), ["run/review.html"])
        self.assertIn(".reports/run/sprites/input/045B.png", files)
        (self.root / "review.html").write_text('<a href="../secret.json">link</a>')
        with self.assertRaises(ValueError):
            pc.reports(self.root, "run/", files)

    def test_generation_source_and_attempt(self):
        from uo_comfy_ids import completion_ms
        self.assertIn("fileTime", pc.generation_info(self.root, "045B", False))
        job = self.root / "sprites/jobs/045B"
        job.mkdir(parents=True)
        stamp = 1797715764794
        event = ["execution_success", dict(prompt_id="job", timestamp=stamp)]
        history = dict(status=dict(messages=[event]))
        self.assertIsNone(completion_ms(history, "other"))
        pc.write(job / "receipt.json", dict(prompt_id="job", completedAtMs=completion_ms(history, "job")))
        pc.write(job / "detail.json", dict(selected=2, attempts=[{}, dict(settings=dict(profile="reference-v1"))]))
        result = pc.generation_info(self.root, "045B", True)
        self.assertEqual(result["profile"], "reference-v1")
        self.assertEqual(result["attempt"], 2)
        self.assertEqual(result["generatedAt"], "2026-12-20T08:29:24+11:00")
