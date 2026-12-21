import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import uo_checkpoint as cp
import uo_patrol as patrol
import uo_queue


class PatrolTests(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = base / "queue-1234567890abcdef"
        self.root.mkdir()
        self.enterContext(patch.object(cp, "BASE", base))
        plist = base / "installed"
        plist.touch()
        self.enterContext(patch.multiple(patrol, PLIST=plist, STORE=base/"watch"))
        self.enterContext(patch("subprocess.run", side_effect=AssertionError("Unexpected external notification")))
        self.identity = self.enterContext(patch.object(patrol, "identity", return_value="start1"))
        self.state = uo_queue.schedule(["0001"], {"0001":{"name":"wood"}})
        (self.root / "plan.json").write_bytes(cp.encode(self.state))
        uo_queue.checkpoint(self.root, self.state)
        self.path = patrol.STORE/(self.root.name+".json")
        patrol.track(self.root)

    def messages(self):
        log = patrol.STORE / "events.jsonl"
        return [json.loads(row)["message"] for row in log.read_bytes().splitlines()] if log.exists() else []

    def test_local_and_terminal(self):
        patrol.run()
        self.assertEqual(self.messages(), [])
        self.assertTrue((self.root/"queue.watch.json").is_file())
        patrol.track(self.root, True)
        self.assertEqual(len(self.messages()), 1)
        self.assertTrue(json.loads(self.path.read_bytes())["finished"])
        self.path.touch()
        self.root.rename(self.root.parent/"offline")
        patrol.run()
        self.assertEqual(len(self.messages()), 1)
    def test_pid_reuse_and_repeat_alert(self):
        self.identity.return_value = "another start"
        patrol.run()
        patrol.run()
        self.assertEqual(len(self.messages()), 1)
        self.assertIn("退出", self.messages()[-1])
        self.identity.return_value = "start1"
        patrol.run()
        self.assertIn("恢复", self.messages()[-1])

    def test_stale_corrupt_offline(self):
        with patch.object(patrol.time,"time",return_value=time.time()+901):
            patrol.run()
        self.assertIn("stale", self.messages()[-1])
        (self.root/"queue.backup.json").unlink()
        patrol.run()
        self.assertIn("备份缺失", self.messages()[-1])
        (self.root/"queue.json").write_text("{")
        patrol.run()
        self.assertIn("读取失败", self.messages()[-1])
        self.assertEqual((self.root/"queue.json").read_text(), "{")

    def test_circuit(self):
        self.state["blocked"]["wood"] = "bad"
        uo_queue.checkpoint(self.root,self.state)
        patrol.run()
        self.assertIn("熔断",self.messages()[-1])
