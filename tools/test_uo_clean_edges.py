import unittest

import cv2
import numpy as np
from PIL import Image

from uo_comfy_material import finish_rgb
from uo_detail_check import check_edge


class EdgeTests(unittest.TestCase):
    def test_white_background_and_paper(self):
        for tone in ([44, 28, 12], [240, 233, 218], [255, 255, 255]):
            src = np.zeros((9, 9, 4), np.uint8)
            src[2:-2, 2:-2] = [*tone, 255]
            alpha = cv2.resize(src[:, :, 3].astype(np.float32) / 255, (36, 36))
            base = np.full((36, 36, 3), tone, np.float32) / 255
            matte = base * alpha[..., None] + (1 - alpha[..., None])
            rgb = finish_rgb(base, matte, matte, alpha, alpha)
            band = (alpha > 0) & (alpha < 1)
            np.testing.assert_allclose(rgb[band], base[band], atol=1e-6)
            self.assertFalse(rgb[alpha == 0].any())
            final = np.dstack((rgb, alpha))
            check_edge(Image.fromarray(src), Image.fromarray((255 * final).astype('uint8')))
            if tone[0] < 150:
                final[band, :3] = 1
                with self.assertRaises(ValueError):
                    check_edge(Image.fromarray(src), Image.fromarray((255 * final).astype('uint8')))

    def test_no_halo_or_hue_shift_at_interior_step(self):
        base = np.full((20, 30, 3), [0.2, 0.3, 0.4], np.float32)
        base[:, 14] += 0.075
        base[:, 15] += 0.225
        base[:, 16:] += 0.3
        mask = np.ones(base.shape[:2], np.float32)
        color = finish_rgb(base, base, base, mask, mask)
        self.assertGreater(color[:, 15].mean() - color[:, 14].mean(), 0.15)
        self.assertLessEqual(color.max(), base.max())
        self.assertGreaterEqual(color.min(), base.min())
        np.testing.assert_allclose(color[:, :, 1] - color[:, :, 0], 0.1, atol=1e-6)

    def test_rounded_solid_and_assembly_bypass(self):
        from uo_comfy_material import rounded_coverage
        from uo_comfy_ids import preserve_finish
        mask = np.zeros((50,50), np.float32)
        cv2.ellipse(mask,(25,25),(21,12),45,0,360,1,-1)
        smooth = rounded_coverage(mask)
        self.assertLess(abs(float(smooth.sum()) / (16*mask.sum()) - 1),.005)
        self.assertTrue(np.any((smooth>0)&(smooth<1)))
        settings = {"prompt":"test"}
        preserve_finish(settings,"barrel","wood",{"pieces":["A","B"]})
        self.assertEqual(settings,{"prompt":"test"})
        preserve_finish(settings,"barrel","wood")
        self.assertEqual(settings["finishProfile"],"barrel")

    def test_palette_restores_warmth_without_flattening_texture(self):
        from uo_comfy_material import restore_palette
        src = np.full((15,15,3),[.6,.4,.15],np.float32)
        paint = np.full((60,60,3),[.3,.25,.2],np.float32)
        paint[:,::2] += .06
        result = restore_palette(paint,src,np.ones((15,15),np.float32),np.ones((60,60),np.float32))
        np.testing.assert_allclose(result.mean((0,1)),src[0,0],atol=.01)
        self.assertGreater(float(result[30,30,0]-result[30,31,0]),.05)

    def test_technical_fallback_for_passed_visual_review(self):
        from uo_production import surface_flags,plan
        record = {"selected":1,"attempts":[{"measurements":{"issues":["jaggies","darkening"]}}]}
        report = {"ids":["1097"],"groups":{},"checks":{"1097":{"detail":record}}}
        flags = surface_flags(report)
        self.assertIn("Smooth",flags["1097"]["repair"])
        self.assertEqual(plan(report,flags)["ids"],["1097"])
