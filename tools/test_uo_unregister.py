"""Exercise PC15 registration and withdrawal with isolated project and client packs."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from PIL import Image

import hd_static_queue as q


class WithdrawPublished(TestCase):
    def setUp(self):
        self.root = root = Path(self.enterContext(TemporaryDirectory()))
        paths = {k: root / v.relative_to(q.ROOT) for k, v in vars(q).items()
                 if k.isupper() and isinstance(v, Path) and v.is_relative_to(q.ROOT)}
        self.enterContext(mock.patch.multiple(q, **paths, CATALOG=root / "catalog.json"))
        for file in paths.values():
            file.parent.mkdir(parents=True, exist_ok=True)
        q.SOURCE_DIR.mkdir(exist_ok=True)
        q.SKARA_PY.write_text(q.dump_authored({1: "wood"}))
        q.write_json(q.CATALOG, {"resources": []})
        q.write_json(q.REVIEW_JSON, {"items": []})
        for cfg in ["Debug", "Release"]:
            pack = root / "bin" / cfg / "net10.0/osx-arm64/Data/WorldMaterials/SkaraHD"
            pack.mkdir(parents=True)
            q.write_json(pack / "manifest.json", {"tiles": []})
        q.write_json(q.MANIFEST, {"tiles": []})
        self.paths, self.hashes = {}, {}
        self.item = dict(hex="1097", name="barrel", width=1, height=1, material="wood",
                         worldStatic=True, channels={})
        for key, mode in [("albedo", "RGBA"), ("normal", "RGB"), ("roughness", "L"),
                          ("ao", "L"), ("faces", "L")]:
            name = f"1097-{key}.png"
            path = self.paths[name] = root / name
            Image.new(mode, (4, 4), (87, 71, 51, 255) if mode == "RGBA" else 85).save(path)
            digest = self.hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            self.item["channels"][key] = {"sha256": digest}
        q.register_published(self.item, self.paths)

    def snapshot(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_reverse_then_reapprove(self):
        packs = q._runtime_packs()
        self.assertEqual(len(packs), 3)
        before = self.snapshot()
        q.unregister_published("1097", self.hashes)
        self.assertEqual(q.load_authored(), {1: "wood"})
        self.assertNotIn("1097", q.REGISTRY_MD.read_text())
        self.assertEqual([r["graphic"] for r in q.read_json(q.REGISTRY_JSON)["items"]], [1])
        self.assertEqual(q.read_json(q.PENDING_JSON)["items"], [])
        for pack in packs.values():
            self.assertEqual(q.read_json(pack / "world-statics.json")["tiles"], [])
        for path, data in before.items():
            if path.suffix == ".png":
                self.assertEqual(path.read_bytes(), data)
        withdrawn = self.snapshot()
        q.unregister_published("1097", self.hashes)
        self.assertEqual(self.snapshot(), withdrawn)
        q.register_published(self.item, self.paths)
        for pack in packs.values():
            path = pack / "world-statics.json"
            self.assertEqual(path.read_bytes(), before[path])
        self.assertEqual(q.load_authored()[0x1097], "wood")

    def test_mismatch_blocks_entire_change(self):
        (q._runtime_packs()["Release"] / "1097-normal.png").write_bytes(b"other")
        before = self.snapshot()
        with self.assertRaises(ValueError):
            q.unregister_published("1097", self.hashes)
        self.assertEqual(self.snapshot(), before)

    def test_write_failure_restores_entire_change(self):
        before = self.snapshot()
        replace = q.replace_bytes

        def fail(path, data):
            if path == q.REGISTRY_JSON:
                raise OSError("injected failure")
            replace(path, data)

        with mock.patch.object(q, "replace_bytes", fail), self.assertRaises(OSError):
            q.unregister_published("1097", self.hashes)
        self.assertEqual(self.snapshot(), before)
