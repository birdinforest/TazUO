"""Regression checks for the Britain native palette and coverage constraints."""

import unittest

import numpy as np
from native_color import expand, lock_color, validate


class NativeColorTests(unittest.TestCase):
    def setUp(self):
        self.source = np.array(
            [
                [[25, 56, 34, 255], [113, 111, 44, 255], [41, 41, 41, 255]],
                [[88, 5, 95, 255], [11, 56, 22, 255], [255, 255, 255, 0]],
            ],
            np.uint8,
        )
        self.result = expand(self.source)

    def test_repaint_with_wrong_colors_keeps_native_palette_and_purple(self):
        texture = np.random.default_rng(32).integers(0, 256, (8, 12, 3), np.uint8)
        rgb, alpha = lock_color(self.source, texture)
        checks, stats = validate(self.source, np.dstack((rgb, alpha)))
        self.assertEqual(checks["nativePurple"], 16)
        self.assertEqual(checks["magenta"], 0)
        self.assertEqual(stats["paletteSize"], 5)
        self.assertGreater(stats["redistributed"], 0)

    def test_single_channel_drift(self):
        self.result[0, 0, 0] += 1
        with self.assertRaisesRegex(ValueError, "palette"):
            validate(self.source, self.result)

    def test_color_counts_changed_even_though_average_is_equal(self):
        self.result[0, 0, 1] -= 1
        self.result[0, 1, 1] += 1
        with self.assertRaisesRegex(ValueError, "palette"):
            validate(self.source, self.result)

    def test_partial_hue_swap_with_same_histogram(self):
        self.result[0, [0, 8]] = self.result[0, [8, 0]]
        with self.assertRaisesRegex(ValueError, "region"):
            validate(self.source, self.result)

    def test_transparent_mask(self):
        self.result[5, 9, 3] = 255
        with self.assertRaisesRegex(ValueError, "Coverage"):
            validate(self.source, self.result)


if __name__ == "__main__":
    unittest.main()
