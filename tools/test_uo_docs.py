"""Check offline recovery and Git snapshot isolation without touching the LAN."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import uo_docs as docs


class DocsTests(unittest.TestCase):
    def test_offline_retry_and_skip(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            state = base / "state"
            dest = base / "docs"
            (base / "engine").mkdir()
            (base / "engine/uo_assembly.py").touch()
            with (
                patch.object(docs, "VOLUME") as mount,
                patch.object(docs, "DEST", dest),
                patch.object(docs, "git", return_value=docs.BRANCH.encode()),
                patch.object(
                    docs, "payload", return_value={"manifest.json": b"version"}
                ),
            ):
                mount.is_mount.return_value = False
                with self.assertRaises(OSError):
                    docs.update(state, automatic=True)
                self.assertTrue((state / "pending").exists())
                mount.is_mount.return_value = True
                docs.update(state, automatic=True)
                self.assertFalse((state / "pending").exists())
                self.assertEqual((dest / "manifest.json").read_bytes(), b"version")
                mount.is_mount.return_value = False
                docs.update(state, automatic=True)
                with self.assertRaises(OSError):
                    docs.update(state, check=True)

    def test_committed_contents_only(self):
        paths = b"docs/uo-production.md\0tools/uo-comfy-ids.md\0tools/unrelated.py\0"
        with patch.object(docs, "git", side_effect=[paths, b"first", b"second"]) as git:
            result = docs.payload("abc")
        self.assertEqual(result["00-START.txt"], b"first")
        self.assertEqual(result["01-Technical.txt"], b"second")
        git.assert_any_call("show", "abc:docs/uo-production.md")
        self.assertNotIn(b"unrelated", result["manifest.json"])
