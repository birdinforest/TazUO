"""Run real scheduling, checkpoint writes and contact sheets without model calls."""

import argparse
import contextlib
import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import requests
import uo_queue as queue
from PIL import Image
from uo_comfy_ids import read, write


class QueueTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ids = [f"{n:04X}" for n in range(220)]
        self.rows = {c: {"name": "wood"} for c in self.ids}
        self.fail = set()
        self.flags = {}
        self.calls = []
        self.reviews = []
        self.repairs = []
        self.disconnect = None
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.stack.enter_context(patch("uo_workstation.run", self.generate))
        self.stack.enter_context(patch("uo_astra_review.inspect_image", self.review))
        self.stack.enter_context(patch("uo_queue.repair_unit", self.repair))

    def fixture(self, ids, root, color):
        folder = root / "sprites"
        for sub in ("input", "4x"):
            (folder / sub).mkdir(exist_ok=True, parents=True)
        rows = {}
        items = {}
        for c in ids:
            src = folder / "input" / (c + ".png")
            dst = folder / "4x" / (c + ".png")
            Image.new("RGBA", (3, 3), "blue").save(src)
            Image.new("RGBA", (12, 12), color).save(dst)
            digest = hashlib.sha256(dst.read_bytes()).hexdigest()
            maps = {}
            for name in ("ao", "normal", "roughness", "faces"):
                (folder / "4x" / f"{c}-{name}.png").write_bytes(dst.read_bytes())
                maps[name] = digest
            rows[c] = {
                "warnings": [],
                "status": "needs-review",
                "sha256": digest,
                "channels": maps,
            }
            items[c] = {
                "action": "candidate",
                "original": hashlib.sha256(src.read_bytes()).hexdigest(),
                "candidate": digest,
            }
        groups = {"pair": {"pieces": ids}} if len(ids) > 1 else {}
        write(
            folder / "input/metadata.json",
            {c: {"sourceSize": [3, 3], "name": "wood"} for c in ids},
        )
        write(
            folder / "report.json",
            {"ids": ids, "groups": groups, "checks": rows, "errors": {}},
        )
        write(folder / "windows-extraction.json", {"snapshot": "v1"})
        write(root / "status.json", {"ids": ids, "stage": "ready", "registered": False})
        (root / queue.SEMANTIC).parent.mkdir()
        write(root / queue.SEMANTIC, {"errors": {}, "items": items})

    def generate(self, ids, root, remote):
        self.calls.append(ids)
        if ids[0] == self.disconnect:
            raise requests.ConnectionError("offline")
        if ids[0] in self.fail:
            raise ValueError("bad sprite")
        self.fixture(ids, root, "red")

    def repair(self, src, report, task, root):
        self.repairs.append(task["ids"])
        self.fixture(task["ids"], root, "green")

    def review(self, path, ids, receipt):
        self.reviews.append(ids)
        initial = path.parent.name == "initial"
        flags = {
            c: {"issue": self.flags[c], "reason": "mismatch"}
            for c in ids
            if initial and c in self.flags
        }
        return {"flags": flags, "usage": {"input_tokens": 90, "output_tokens": 10}}

    def test_220_via_dispatch_and_idempotent_resume(self):
        args = argparse.Namespace(
            release=[], retry_failed=False, status=False, plan_only=False
        )
        with (
            patch.object(queue.batch, "OUT", self.root),
            patch.object(
                queue.batch,
                "inventory",
                return_value=(None, self.rows, {"ids": self.ids}),
            ),
            patch.object(queue, "ensure_art_dir", lambda p: p.mkdir(exist_ok=True)),
        ):
            queue.dispatch(self.ids, args)
            queue.dispatch(self.ids, args)
        state = read(next(self.root.glob("queue-*/queue.json")))
        self.assertEqual([w["items"] for w in state["waves"]], [10] + [20] * 10 + [10])
        self.assertEqual(len(self.calls), 220)
        self.assertEqual(len(self.reviews), 22)
        self.assertEqual(state["summary"]["tokens"], 2200)
        self.assertEqual(state["summary"]["counts"], {"manual-review": 220})
        self.assertFalse(state["registered"])

    def test_isolation_network_resume_and_explicit_retry(self):
        state = queue.schedule(self.ids[:11], self.rows)
        self.fail.add("0002")
        self.disconnect = "0005"
        with self.assertRaises(requests.ConnectionError):
            queue.execute(self.root, state)
        state = read(self.root / "queue.json")
        self.disconnect = None
        queue.execute(self.root, state)
        self.assertEqual(self.calls.count(["0000"]), 1)
        self.assertEqual(state["summary"]["counts"], {"failed": 1, "manual-review": 10})
        self.fail.clear()
        queue.recover(state, [], True)
        queue.execute(self.root, state)
        self.assertEqual(self.calls.count(["0002"]), 2)
        self.assertEqual(self.calls.count(["0000"]), 1)
        self.assertEqual(state["summary"]["counts"], {"manual-review": 11})

    def test_assembly_boundary_and_repair(self):
        self.rows.update({c: {"name": "scaffold"} for c in ("12B1", "12B2", "1564")})
        state = queue.schedule([*self.ids[:9], "12B1", "1564", "12B2"], self.rows)
        self.flags = {"12B2": "structure"}
        queue.execute(self.root, state)
        self.assertEqual(self.repairs, [["12B1", "12B2"]])
        self.assertEqual(state["summary"]["exceptions"], {"1564": ["1565"]})
        self.assertEqual(state["waves"][0]["items"], 11)
        self.assertEqual(self.reviews[-1], ["12B1", "12B2"])

    def test_bounded_style_repairs_and_selection(self):
        state = queue.schedule(["0000"], self.rows)
        flags = {"0000": {"issue": "structure", "style": "mismatch", "reason": "flat"}}
        with patch("uo_queue.audit_many", return_value=(flags, [])):
            queue.execute(self.root, state)
        unit = state["units"]["0000"]
        self.assertEqual(len(unit["trials"]), 3)
        self.assertTrue(unit["trials"][-1]["folder"].endswith("/repair-2"))
        self.assertEqual(unit["selected"], unit["source"])
        self.assertNotIn("revised", unit)
        self.assertIn("0000", state["summary"]["quarantined"])
        queue.execute(self.root, state)
        self.assertEqual(len(self.repairs), 2)

    def test_streak_during_local_work(self):
        self.fail.update(self.ids[:3])
        self.rows["0009"]["name"] = "rock"
        state = queue.schedule(self.ids[:11], self.rows)
        queue.execute(self.root, state)
        self.assertEqual(len(self.calls), 4)
        self.assertIn(["0009"], self.calls)
        self.assertEqual(
            state["summary"]["counts"], {"failed": 3, "held": 7, "manual-review": 1}
        )
        self.assertIn("consecutive", state["blocked"]["wood"])

    def test_quality_rate_at_threshold_and_release(self):
        self.flags = {
            "0000": "detail",
            "0002": "material",
            "0004": "structure",
            "0006": "uncertain",
        }
        self.rows["000B"]["name"] = "rock"
        state = queue.schedule(self.ids[:12], self.rows)
        queue.execute(self.root, state)
        self.assertEqual(state["waves"][0]["defectRate"], 0.3)
        self.assertIn("wood", state["blocked"])
        self.assertEqual(state["summary"]["counts"], {"manual-review": 11, "held": 1})
        self.assertEqual(state["summary"]["astraOutstanding"], ["0006"])
        self.assertEqual(self.reviews[1], ["0000", "0002", "0004"])
        queue.recover(state, ["wood"], False)
        queue.execute(self.root, state)
        self.assertEqual(state["summary"]["counts"], {"manual-review": 12})
        self.assertEqual(len(self.repairs), 3)

    def test_astra_streak_across_waves_below_rate(self):
        self.flags = {c: "material" for c in self.ids[8:11]}
        state = queue.schedule(self.ids[:31], self.rows)
        queue.execute(self.root, state)
        self.assertEqual(state["summary"]["counts"]["held"], 1)
        self.assertIn("consecutive material", state["blocked"]["wood"])
        self.assertTrue(all(w["defectRate"] < 0.3 for w in state["waves"]))

    def test_review_outage_does_not_regenerate(self):
        state = queue.schedule(self.ids[:4], self.rows)
        with (
            patch("uo_queue.audit_many", side_effect=RuntimeError("audit unavailable")),
            self.assertRaises(RuntimeError),
        ):
            queue.execute(self.root, state)
        state = read(self.root / "queue.json")
        self.assertEqual(state["waves"][0]["phase"], "initial")
        queue.execute(self.root, state)
        self.assertEqual(len(self.calls), 4)
        self.assertEqual(len(self.reviews), 1)

    def test_repair_failure_only_retries_repair(self):
        self.flags = {"0001": "material"}
        state = queue.schedule(self.ids[:10], self.rows)
        with patch("uo_queue.repair_unit", side_effect=RuntimeError("bad revision")):
            queue.execute(self.root, state)
        self.assertEqual(state["summary"]["counts"], {"manual-review": 9, "failed": 1})
        queue.recover(state, [], True)
        queue.execute(self.root, state)
        self.assertEqual(len(self.calls), 10)
        self.assertEqual(self.repairs, [["0001"]])
        self.assertEqual(self.reviews[-1], ["0001"])
        self.assertEqual(state["summary"]["counts"], {"manual-review": 10})

    def test_large_inventory_extraction(self):
        graphics = [f"{n:04X}" for n in range(1025)]

        def extract(ids, rows, out, save_images):
            write(out / "catalog-extraction.json", {"snapshot": "v1", "ids": ids})
            return {c: {"originalBounds": [0, 0, 1, 1]} for c in ids}

        with (
            patch.object(queue.batch, "OUT", self.root),
            patch.object(
                queue.batch, "windows_sources", side_effect=extract
            ) as extractor,
        ):
            queue.batch.preflight(None, {}, {"ids": graphics})
        self.assertEqual(
            [len(call.args[0]) for call in extractor.call_args_list], [512, 512, 1]
        )
        self.assertEqual(len(read(self.root / "catalog.json")), 1025)

    def test_queue_entry_pause_and_status(self):
        import uo_production

        src = self.root / "batch.txt"
        src.write_text("\n".join(self.ids[:12]))
        args = ["production", str(src)]
        self.disconnect = "0003"
        with (
            patch.object(queue.batch, "OUT", self.root),
            patch.object(
                queue.batch,
                "inventory",
                return_value=(None, self.rows, {"ids": self.ids}),
            ),
            patch.object(queue, "ensure_art_dir", lambda p: p.mkdir(exist_ok=True)),
        ):
            with patch("sys.argv", args), self.assertRaises(requests.ConnectionError):
                uo_production.main()
            path = next(self.root.glob("queue-*/queue.json"))
            self.assertIn("offline", read(path)["summary"]["paused"])
            with patch("sys.argv", args + ["--status"]):
                uo_production.main()
            self.assertEqual(len(self.calls), 4)
            self.disconnect = None
            with patch("sys.argv", args):
                uo_production.main()
            self.assertNotIn("paused", read(path)["summary"])
            self.assertEqual(len(self.calls), 13)

    def test_corrupt_channel_before_audit_is_isolated(self):
        state = queue.schedule(self.ids[:10], self.rows)
        with (
            patch("uo_queue.inspect", side_effect=KeyboardInterrupt),
            self.assertRaises(KeyboardInterrupt),
        ):
            queue.execute(self.root, state)
        saved = read(self.root / "queue.json")
        folder = self.root / saved["units"]["0002"]["source"]
        (folder / "sprites/4x/0002-normal.png").write_bytes(b"bad")
        queue.execute(self.root, saved)
        self.assertEqual(saved["summary"]["counts"], {"manual-review": 9, "failed": 1})
        self.assertNotIn("0002", self.reviews[0])
        self.assertEqual(len(self.calls), 10)

    def test_refusal_changes_queue_and_freezes_per_item(self):
        ids = self.ids[:2]
        args = argparse.Namespace(release=[], retry_failed=False, status=False, plan_only=False)
        with (patch.object(queue.batch, "OUT", self.root),
              patch.object(queue.batch, "inventory", return_value=(None, self.rows, {"ids": ids})),
              patch.object(queue, "ensure_art_dir", lambda p: p.mkdir(exist_ok=True))):
            queue.dispatch(ids, args)
            args.reviewer = {ids[0]: {"note": "凳面加细颗粒", "revision": "old"}}
            queue.dispatch(ids, args)
            queue.dispatch(ids, args)
            notes = list(self.root.rglob("reviewer.json"))
            self.assertEqual(len(notes), 1)
            self.assertEqual(read(notes[0]), args.reviewer)
            self.assertEqual(len(self.calls), 4)
            self.assertEqual(len(list(self.root.glob("queue-*"))), 2)

    def test_rejected_noop_never_reaches_review_even_with_astra_pass(self):
        state = queue.schedule(["0000"], self.rows)
        u = state["units"]["0000"]
        u.update(visualEdit=queue.visual.VERSION, reviewer={"0000": {"note": "描边太重。保留亮度"}})
        previous = self.root / "rejected.png"
        Image.new("RGBA", (12,12), "red").save(previous)
        def review(path, ids, receipt):
            goals = read(path.parent / "correction-goals.json")["0000"]
            self.assertEqual(goals["goals"][:2], ["描边太重", "保留亮度"])
            with Image.open(path) as grid:
                self.assertEqual(grid.width, 208 * 3)
            return {"checks":[dict(id="0000", issue="pass", style="match",
                         corrections=[dict(number=n+1,result="resolved",evidence="描边减少")
                                      for n,_ in enumerate(goals["goals"])])],
                    "flags":{}, "usage":{"input_tokens":1,"output_tokens":1}}
        with (patch.object(queue.batch,"OUT",self.root),
              patch("uo_rework_gate.rejected",return_value=previous),
              patch("uo_astra_review.inspect_image",review),
              patch("uo_queue.repair_unit",lambda src,report,task,folder:self.fixture(task["ids"],folder,"red"))):
            queue.execute(self.root,state)
            queue.execute(self.root,state)
        self.assertEqual(len(u["trials"]),3)
        self.assertEqual(u["stage"],"repair-failed")
        self.assertIn("像素",u["failureReason"])
        self.assertTrue(u["selected"].endswith("repair-2"))
        self.assertEqual(state["summary"]["counts"],{"repair-failed":1})
        queue.uo_checkpoint.validate(state,state)

    def test_repair_requires_explicit_correction_evidence(self):
        state = queue.schedule(["0000"], self.rows)
        u = state["units"]["0000"]
        u.update(visualEdit=queue.visual.VERSION, reviewer={"0000": {"note": "木纹缺失"}})
        previous = self.root / "rejected.png"
        Image.new("RGBA", (12,12), "blue").save(previous)
        def review(path, ids, receipt):
            goals = read(path.parent / "correction-goals.json")["0000"]["goals"]
            corrections = [] if path.parent.name=="initial" else [
                dict(number=n+1,result="resolved",evidence="旧版平涂，新版木纹清晰") for n in range(len(goals))]
            return {"checks":[dict(id="0000",issue="pass",style="match",corrections=corrections)],
                    "flags":{},"usage":{"input_tokens":1,"output_tokens":1}}
        with (patch.object(queue.batch,"OUT",self.root),
              patch("uo_rework_gate.rejected",return_value=previous),
              patch("uo_astra_review.inspect_image",review)):
            queue.execute(self.root,state)
        self.assertEqual(len(u["trials"]),2)
        self.assertEqual(u["acceptance"],"verified")
        self.assertTrue(u["selected"].endswith("/repair"))
        self.assertEqual(u["stage"],"manual-review")
