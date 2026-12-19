"""Exercise damaged reports and recovery in a temporary queue, never on T5."""

import fcntl
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import uo_checkpoint as cp
import uo_queue


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "queue-0123456789abcdef"
        self.root.mkdir()
        self.plan = uo_queue.schedule(["0010"], {"0010": {"name": "wood"}})
        (self.root / "plan.json").write_bytes(cp.encode(self.plan))
        self.state = json.loads(cp.encode(self.plan))
        self.path = self.root / "queue.json"
        uo_queue.checkpoint(self.root, self.state)

    def test_watch_fresh_stale_and_missing(self):
        self.assertFalse(cp.inspect(self.root, time.time(), True)["alerts"])
        self.assertTrue(cp.inspect(self.root, time.time() + 901, True)["alerts"])
        self.path.unlink()
        self.assertTrue(cp.scan(self.base)["reports"][0]["alerts"])
        with self.assertRaises(ValueError):
            cp.load(self.root, self.plan)
        cp.restore(self.root)
        self.assertEqual(cp.load(self.root, self.plan), self.state)

    def test_watch_preserves_verified_copy_and_recovers_truncation(self):
        cp.inspect(self.root, time.time(), True)
        (self.root / "queue.backup.json").write_bytes(b"bad")
        self.path.write_bytes(b"{")
        self.assertTrue(cp.scan(self.base)["reports"][0]["alerts"])
        cp.restore(self.root)
        self.assertEqual(next(self.root.glob("damaged-*.json")).read_bytes(), b"{")
        self.assertEqual(cp.load(self.root, self.plan), self.state)
        with self.assertRaises(ValueError):
            cp.restore(self.root)

    def test_no_overwrite_during_production(self):
        self.path.unlink()
        with (self.base / ".production-queue.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with self.assertRaises(BlockingIOError):
                cp.restore(self.root)
        self.assertFalse(self.path.exists())

    def test_inconsistent_progress_and_no_good_backup(self):
        self.state["summary"]["counts"]["waiting"] = 0
        self.path.write_bytes(cp.encode(self.state))
        (self.root / "queue.backup.json").write_bytes(b"{}")
        self.assertTrue(cp.scan(self.base)["reports"][0]["alerts"])
        with self.assertRaisesRegex(ValueError, "No verified backup"):
            cp.restore(self.root)

    def test_failed_flush_leaves_previous_file(self):
        previous = self.path.read_bytes()
        with (
            patch.object(cp.os, "fsync", side_effect=OSError("full")),
            self.assertRaises(OSError),
        ):
            cp.atomic(self.path, b"partial")
        self.assertEqual(self.path.read_bytes(), previous)
