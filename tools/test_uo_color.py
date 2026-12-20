import tempfile
import unittest
from pathlib import Path
from PIL import Image
from uo_detail_check import color_shift
from uo_production import surface_flags, plan
from uo_workstation import plan_retries
from uo_comfy_ids import write, apply_feedback, preserve_finish


def compare(a,b):
    return color_shift(Image.new("RGBA",(32,32),a), Image.new("RGBA",(128,128),b))


class TestColor(unittest.TestCase):
    def test_luma_boundary_and_gray(self):
        for v in (89,113):
            result=compare((101,)*3,(v,)*3)
            self.assertIsNone(result["hueError"])
            self.assertFalse(result["colorIssues"])
        self.assertIn("brightening",compare((101,)*3,(114,)*3)["colorIssues"])
        self.assertIn("darkening",compare((101,)*3,(88,)*3)["colorIssues"])
        self.assertIn("chroma-shift",compare((100,)*3,(130,90,80))["colorIssues"])

    def test_hue_shortest_arc_and_cancellation(self):
        self.assertLess(compare((255,0,4),(255,4,0))["hueError"],3)
        src=Image.new("RGBA",(32,32),(180,90,90))
        out=Image.new("RGBA",(128,128),(180,120,90))
        out.paste((180,90,120,255),(64,0,128,128))
        self.assertIn("hue-shift",color_shift(src,out)["colorIssues"])

    def test_transparent_rgb(self):
        src=Image.new("RGBA",(30,30),(255,0,255,0))
        src.paste((154,92,49,255),(5,5,24,24))
        out=src.resize((120,120),Image.Resampling.NEAREST)
        out.paste((0,255,100,0),(0,0,20,120))
        result=color_shift(src,out)
        self.assertLess(result["hueError"],.01)
        self.assertEqual(result["colorIssues"],[])

    def test_one_bad_piece_retries_whole_group(self):
        metrics=compare((173,90,39),(35,91,155))
        report=dict(ids=["0001","0002"],groups={"wood":{"pieces":["0001","0002"]}},
                    checks={"0001":{"color":metrics},"0002":{}})
        task=plan(report,surface_flags(report))
        self.assertEqual(task["ids"],report["ids"])
        self.assertEqual(list(task["jobs"]),["wood"])
        cfg={"prompt":"brass sign"}
        apply_feedback(cfg,"brass sign","metal",task["jobs"]["wood"])
        preserve_finish(cfg,"brass sign","metal")
        self.assertEqual(cfg["finishProfile"],"palette")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"jobs/wood").mkdir(parents=True)
            write(root/"jobs/wood/detail.json",dict(attempts=[{}]))
            group=dict(semantic="candidate",comparison=dict.fromkeys(["identity","structure","material"],"match"))
            result=plan_retries(root,dict(groups={"wood":group},items={"0001":dict(group="wood",fidelity=metrics)}))
            self.assertEqual(result["wood"]["attempt"],2)
