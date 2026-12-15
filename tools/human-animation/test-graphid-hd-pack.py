"""Regression check for GraphID pack merging and hard-linked manifest safety."""

from __future__ import annotations

import hashlib
from importlib import import_module
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from PIL import Image


installer = import_module("install-graphid-hd-pack")
validator = import_module("validate-graphid-hd-pack")


def candidate(root: Path, graphic: str, runtime_graphic: str):
    directory = root / graphic
    directory.mkdir(parents=True)
    row = {"group": 0, "direction": 0, "frame": 0, "width": 1, "height": 1,
           "centerX": 0, "centerY": 0}
    for density in (2, 4):
        relative = Path(f"frames-{density}x/group-00/direction-0/") / \
                   f"{graphic}-g00-d0-f00.png"
        path = directory / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (density, density), (200, 70, 30, 255)).save(path)
        row[f"{density}x"] = {"file": relative.as_posix(),
                             "size": [density, density], "center": [0, 0]}
    (directory / "manifest.json").write_text(json.dumps({
        "graphic": graphic, "runtimeGraphic": runtime_graphic,
        "assetVersion": "test", "frameCount": 1, "frames": [row]}))


class GraphIdPackTest(unittest.TestCase):
    def test_new_id_keeps_linked_existing_manifest_intact(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first = root / "first"
            second = root / "second"
            candidate(first, "0x003D", "0x003D")
            candidate(second, "0x1234", "0x4321")
            source_pack = root / "source-pack"
            installer.install(first, source_pack, ["0x003D"], True)
            before = hashlib.sha256((source_pack / "manifest.json").read_bytes()).digest()
            working_pack = root / "working-pack"
            shutil.copytree(source_pack, working_pack, copy_function=os.link)
            installer.install(second, working_pack, ["0x1234"], False)
            validator.validate(working_pack, four_x_only=True)
            self.assertEqual(before,
                             hashlib.sha256((source_pack / "manifest.json").read_bytes()).digest())
            manifest = json.loads((working_pack / "manifest.json").read_text())
            self.assertEqual([target["graphic"] for target in manifest["targets"]],
                             ["0x003D", "0x1234"])
            self.assertEqual(manifest["targets"][1]["runtimeGraphic"], "0x4321")
            self.assertFalse(manifest["targets"][1]["worldEnabled"])
            self.assertNotIn("file", manifest["targets"][0]["frames"][0])
            self.assertFalse(list(working_pack.rglob("frames-2x")))


if __name__ == "__main__":
    unittest.main()
