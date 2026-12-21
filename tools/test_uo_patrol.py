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
        self.calls = self.enterContext(patch.object(patrol, "notify"))
        self.identity = self.enterContext(patch.object(patrol, "identity", return_value="start1"))
        self.state = uo_queue.schedule(["0001"], {"0001":{"name":"wood"}})
        (self.root / "plan.json").write_bytes(cp.encode(self.state))
        uo_queue.checkpoint(self.root, self.state)
        self.path = patrol.STORE/(self.root.name+".json")
        patrol.track(self.root)

    def test_local_and_terminal(self):
        with patch("subprocess.run", side_effect=AssertionError("No other process")):
            patrol.run()
            self.calls.assert_not_called()
            self.assertTrue((self.root/"queue.watch.json").is_file())
            patrol.track(self.root, True)
            self.calls.assert_called_once()
            self.assertTrue(json.loads(self.path.read_bytes())["finished"])
            self.path.touch()
            self.root.rename(self.root.parent/"offline")
            patrol.run()
            self.calls.assert_called_once()

    def test_pid_reuse_and_repeat_alert(self):
        self.identity.return_value = "another start"
        patrol.run()
        patrol.run()
        self.calls.assert_called_once()
        self.assertIn("退出", self.calls.call_args.args[0])
        self.identity.return_value = "start1"
        patrol.run()
        self.assertIn("恢复", self.calls.call_args.args[0])

    def test_stale_corrupt_offline(self):
        with patch.object(patrol.time,"time",return_value=time.time()+901):
            patrol.run()
        self.assertIn("stale", self.calls.call_args.args[0])
        (self.root/"queue.backup.json").unlink()
        patrol.run()
        self.assertIn("备份缺失", self.calls.call_args.args[0])
        (self.root/"queue.json").write_text("{")
        patrol.run()
        self.assertIn("读取失败", self.calls.call_args.args[0])
        self.assertEqual((self.root/"queue.json").read_text(), "{")

    def test_circuit(self):
        self.state["blocked"]["wood"] = "bad"
        uo_queue.checkpoint(self.root,self.state)
        patrol.run()
        self.assertIn("熔断",self.calls.call_args.args[0])
