"""Exercise split publication and manual failure receipts without a live PC15."""
import io
import json
from pathlib import Path
import tempfile
from unittest import TestCase, mock

import uo_pc15 as pc


class FailureProject(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.queue = self.root / "queue-mixed"
        self.receipts = self.root / ".pc15"
        self.receipts.mkdir()
        self.units = {}
        self.uploads = {}
        self.enterContext(mock.patch.multiple(pc, OUT=self.root, LOCAL=self.receipts))
        self.enterContext(mock.patch.object(pc, "ensure_art_dir"))
        self.enterContext(mock.patch.object(pc, "candidate", return_value=({}, {}, {}, "pin", [])))
        self.enterContext(mock.patch.object(pc, "generation_info", return_value={"generatedAt": "now"}))

    def add(self, code, failure):
        folder = self.queue / code / "repair-2" / "sprites"
        folder.mkdir(parents=True)
        (folder / "review.html").write_text("last trial")
        selected = code + "/repair-2"
        self.units[code] = dict(stage="repair-failed" if failure else "manual-review",
            acceptance="failed" if failure else "verified", selected=selected, repair=selected,
            source=code, ids=[code], revised={code: {}}, failureReason="边线过重" if failure else "",
            reviewer={code: dict(note="请改轮廓", revision="old")})

    def publish(self):
        def upload(files, pid, title):
            self.uploads[pid] = files, title
            bundle = json.loads(files[".uo.json"])
            return dict(count=len(bundle["items"]), pages=bundle["pages"])
        pc.write(self.queue / "queue.json", dict(units=self.units, summary={"phase": "done"}))
        with mock.patch.object(pc, "upload", side_effect=upload):
            return pc.publish(self.queue)

    def test_mixed_projects_and_poll(self):
        self.add("1407", True)
        self.add("1420", False)
        normal = self.publish()
        self.assertTrue(normal.startswith("uo-hd-"))
        failed, = self.uploads.keys() - {normal}
        self.assertTrue(failed.startswith("uo-failed-"))
        files, title = self.uploads[failed]
        self.assertIn("修复失败", title)
        bundle = json.loads(files[".uo.json"])
        self.assertTrue(bundle["uoFailure"])
        self.assertEqual(set(bundle["items"]), {"1407"})
        self.assertEqual(bundle["items"]["1407"]["failureReason"], "边线过重")
        self.assertIn("请改轮廓", files["statics/1407/meta.json"].decode())
        self.assertNotIn("statics/1420/meta.json", files)
        self.assertNotIn("statics/1407/meta.json", self.uploads[normal][0])
        record = pc.read(self.receipts / (failed + ".json"))
        self.assertEqual(record["items"]["1407"]["folder"], "1407/repair-2")
        with self.assertRaises(ValueError):
            pc.apply(record, "1407", {})
        with mock.patch.object(pc, "exchange", return_value={}) as poll:
            pc.sync()
            poll.assert_called_once_with({normal: {}, failed: {}})
        self.uploads.clear()
        self.publish()
        self.assertFalse(self.uploads)

    def test_failure_only(self):
        self.add("1407", True)
        failed = self.publish()
        self.assertTrue(failed.startswith("uo-failed-"))
        self.assertEqual(set(self.uploads), {failed})
        with mock.patch.object(pc, "exchange") as poll:
            pc.sync()
            poll.assert_called_once_with({failed: {}})
        record = pc.read(self.receipts / (failed + ".json"))
        decision = dict(revision="pin", status="approved", at="now")
        with self.assertRaises(ValueError):
            pc.apply(record, "1407", decision)
        decision["manualFailureReview"] = True
        with mock.patch.object(pc, "candidate", return_value=({"name":"wood"}, {}, {}, "pin", [])), \
             mock.patch.object(pc.registry, "load_manifest_statics", return_value=[]), \
             mock.patch.object(pc.registry, "load_authored", return_value={}), \
             mock.patch.object(pc.registry, "register_published") as register:
            pc.apply(record, "1407", decision)
            register.assert_called_once()
        decision.update(status="refused", history=[dict(status="approved")])
        with mock.patch.object(pc.registry, "unregister_published") as revoke:
            pc.apply(record, "1407", decision)
            revoke.assert_called_once_with("1407", {})

    def test_cannot_relabel_unverified_or_swap_selected(self):
        self.add("1407", False)
        u = self.units["1407"]
        del u["acceptance"]
        with self.assertRaisesRegex(ValueError, "Unverified"):
            self.publish()
        u.update(acceptance="verified", selected="1407")
        with self.assertRaisesRegex(ValueError, "Mismatched"):
            self.publish()
        self.assertFalse(self.uploads)

    def test_no_partial_trial_or_replacement_after_gate(self):
        self.add("1407", False)
        self.publish()
        with self.assertRaisesRegex(ValueError, "full queue"):
            pc.publish(self.queue / "1407" / "repair-2")
        with self.assertRaisesRegex(ValueError, "fresh verification"):
            pc.build(self.queue, version="different")

    def test_remote_upload_requires_readonly_support(self):
        transfer = mock.MagicMock()
        transfer.__enter__.return_value.stdin = io.BytesIO()
        transfer.__enter__.return_value.wait.return_value = 0
        with mock.patch.object(pc.subprocess, "run"), mock.patch.object(
            pc.subprocess, "Popen", return_value=transfer
        ), mock.patch.object(pc, "remote") as remote:
            pc.upload({".uo.json": b"{}"}, "uo-failed-test", "failure")
        script = remote.call_args_list[0].args[0]
        compile(script, "pc15-upload", "exec")
        self.assertIn("SUPPORTS_UO_FAILURE", script)
        self.assertIn("uoFailure=failed", script)
