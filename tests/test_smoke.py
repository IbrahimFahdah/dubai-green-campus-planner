import sys
from pathlib import Path
import unittest

from sample_fixture import SAMPLE

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "viz-agent"))
from smoke import prepare, verify


class SmokeTests(unittest.TestCase):
    def setUp(self):
        self.items, _, self.shapes = prepare(SAMPLE)
        self.vertices = {i["id"]: [[x,y,z] for z in i["z"] for x,y in i["ring"]]
                         for i in self.items}

    def test_fixture_dimensions(self):
        self.assertLess(verify(self.items, self.shapes, self.vertices), .001)
        for key, expected in {
            "b1": (40,20,0,70,40,12), "hq": (110,10,0,140,50,20),
            "r1": (89,-10,-.08,101,70,0), "c1": (70,28,7.6,110,32,8),
            "pv1": (40,45,4,60,51,4.3)
        }.items():
            for actual, target in zip(self.vertices[key][0]+self.vertices[key][6], expected):
                self.assertAlmostEqual(actual,target,delta=.001)

    def test_reject_shifted_bridge(self):
        self.vertices["c1"][4][0] += .01
        with self.assertRaises(ValueError):
            verify(self.items, self.shapes, self.vertices)

    def test_reject_wrong_height(self):
        self.vertices["b1"][6][2] *= 1000
        with self.assertRaises(ValueError):
            verify(self.items, self.shapes, self.vertices)
