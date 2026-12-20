"""Exercise city inventory and linked units without workstation access."""

import os
import unittest
from unittest.mock import patch

import uo_comfy_ids as batch
import uo_queue


class CityTests(unittest.TestCase):
    def test_concave_cubic_corner(self):
        source = batch.Image.new("RGBA", (4, 4))
        source.paste((0, 0, 0, 255), (2, 2, 4, 4))
        source.putpixel((3, 1), (0, 0, 0, 255))
        cfg = {"items": {
            "a": dict(canvasPosition=[2, 0], sourceSize=[2, 4]),
            "b": dict(canvasPosition=[0, 2], sourceSize=[2, 2]),
        }}
        rgba = batch.Image.new("RGBA", (16, 16))
        for xy, alpha in zip([(7, 7), (8, 7), (7, 8), (8, 8)], [14, 27, 38, 73]):
            rgba.putpixel(xy, (1, 2, 3, alpha))
        fixed, _ = batch.balance_corner(rgba, source, cfg)
        self.assertEqual(fixed.getpixel((7, 7)), (0, 0, 0, 0))
        for axis in (0, 1):
            batch.np.testing.assert_array_equal(
                batch.np.asarray(fixed)[:, :, 3].sum(axis),
                batch.np.asarray(rgba)[:, :, 3].sum(axis))
        for xy, alpha in [((7, 7), 17), ((6, 7), 1), ((8, 8), 14),
                          ((8, 7), 255), ((7, 8), 0)]:
            bad = rgba.copy()
            bad.putpixel(xy, (1, 2, 3, alpha))
            self.assertIsNone(batch.balance_corner(bad, source, cfg))
        source.putpixel((1, 1), (1, 2, 3, 255))
        self.assertIsNone(batch.balance_corner(rgba, source, cfg))

    def test_city_scope_and_protected_ids(self):
        def row(code, category="建筑与铺面", kind="static", excluded=None):
            return dict(graphic=code, category=category, kind=kind, excluded=excluded)

        rows = [
            row("0001", "其他静态"),
            row("0002", "陈设与设施"),
            row("0003", kind="land"),
            row("0004", excluded="hidden"),
            row("0005"),
            row("0006"),
            row("0007"),
            row("0008"),
        ]
        data = {
            "inventory.json": {
                "inputs": {"baseMulRoot": "."},
                "scans": {"base": {"city": {"rows": rows}}},
            },
            "hd-static-registry.json": {"items": [dict(hex="0005", inManifest=True)]},
            "hd-static-review.json": {"items": [dict(hex="0006")]},
        }
        with (
            patch.object(batch, "read", side_effect=lambda p: data[p.name]),
            patch("hd_static_queue.load_manifest_statics", return_value=[dict(graphic=7)]),
            patch.dict(os.environ, UO_CITY_ALL="0"),
        ):
            self.assertEqual(batch.inventory()[2]["ids"], ["0001"])
            os.environ["UO_CITY_ALL"] = "1"
            audit = batch.inventory()[2]
            self.assertEqual(audit["ids"], ["0001", "0002", "0008"])
            self.assertEqual(audit["review"], ["0006"])
            self.assertEqual(audit["runtimeWithoutRegistry"], ["0007"])

    def test_double_door_not_scheduled_separately(self):
        rows = {c: {"name": "wooden door"} for c in ["06A5", "06A7"]}
        unit = uo_queue.schedule(["06A5"], rows)["units"]["06A5"]
        self.assertEqual(unit["stage"], "incomplete")
        self.assertEqual(unit["missing"], ["06A7"])
        full = uo_queue.schedule(list(rows), rows)["units"]
        self.assertEqual(full["06A5-06A7"]["ids"], list(rows))
