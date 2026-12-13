"""Only the downloaded Deira context is used. Edits exercise the proposal API in memory."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "planner-api"))
from main import EAST, HQ, Edit, Plan, context, fixed_context, baseline, calculate, convert, reverse, forward, Point
from shapely.ops import nearest_points


class DeiraTests(unittest.TestCase):
    def setUp(self):
        self.plan = Plan(lot=680619106, edits=[], levels=0)
        self.site = context[self.plan.lot][0]
        self.hq = context[HQ][0]
        self.aisle = context[1034273314][0]
        self.row = self.aisle.buffer(1,cap_style="flat")

    def add(self,kind,geom):
        line = geom if geom.geom_type == "LineString" else geom.exterior
        self.plan.edits.append(Edit(id=str(len(self.plan.edits)),kind=kind,
            points=list(convert(line,reverse).coords), height=8, floors=2, width=2))

    def test_baseline(self):
        self.assertEqual(context[HQ][1]["name"],"Dubai Municipality")
        self.assertIsNone(context[HQ][1]["height"])
        self.assertAlmostEqual(self.hq.distance(Point(*forward.transform(55.312168,25.2646373))),5.268,places=2)
        edge=self.site.intersection(context[436235114][0])
        self.assertEqual(edge.area,0)
        self.assertGreater(edge.length,33)
        self.assertTrue(any(p["name"]=="Baniyas Road" for g,p in context.values()))
        self.assertAlmostEqual(self.site.area,15779.19,places=2)
        metrics=calculate(self.plan)["metrics"]
        self.assertEqual(metrics["gfa"],0)
        self.assertIsNone(metrics["parking"])
        self.assertLess(self.site.hausdorff_distance(convert(convert(self.site,reverse),forward)),.001)
        self.assertEqual([k for k,(_,p) in context.items() if p["kind"]=="lot"],[EAST])
        for lot in [301442763,301442762]:
            self.plan.lot=lot
            with self.assertRaisesRegex(ValueError,"east of HQ"):
                calculate(self.plan)

    def test_hq_display(self):
        from shapely.geometry import shape
        parts=baseline()["hqModel"]
        self.assertEqual(sum(p["properties"]["part"]=="office" for p in parts),7)
        for item in parts:
            g=convert(shape(item["geometry"]),forward)
            self.assertTrue(g.is_valid and self.hq.buffer(.001).covers(g))
            p=item["properties"]
            self.assertTrue(p["estimated"] and 0 <= p["base"] < p["top"])
        self.assertIsNone(context[HQ][1]["height"])

    def test_metrics_and_overlap(self):
        self.add("building",self.row)
        result=calculate(self.plan)
        m=result["metrics"]
        self.assertAlmostEqual(m["footprint"],self.row.area,places=5)
        self.assertAlmostEqual(m["gfa"],self.row.area*2,places=5)
        self.assertAlmostEqual(m["far"],self.row.area*2/self.site.area)
        self.assertFalse(result["warnings"])
        self.add("green",self.row)
        with self.assertRaisesRegex(ValueError,"overlaps"):
            calculate(self.plan)
        self.plan.edits.pop(0)
        self.assertAlmostEqual(calculate(self.plan)["metrics"]["landscape"],100*self.row.area/self.site.area)

    def test_paths_canopy_and_parking(self):
        self.add("path",self.aisle)
        self.add("canopy",self.row)
        self.plan.levels=2
        self.assertIsNone(calculate(self.plan)["metrics"]["parking"])
        self.plan.surface=0
        self.plan.per_level=35
        result=calculate(self.plan)
        self.assertEqual(result["metrics"]["parking"],70)
        self.assertAlmostEqual(result["metrics"]["solar"],self.row.area,places=5)
        self.assertAlmostEqual(result["features"][0]["properties"]["length"],self.aisle.length,places=5)

    def test_internal_routes(self):
        road=context[1034273320][0]
        for kind in ("path","building","green","canopy"):
            self.plan.edits.clear()
            self.add(kind,road if kind=="path" else road.buffer(1,cap_style="flat"))
            self.assertFalse(calculate(self.plan)["warnings"])
        for key,(g,p) in context.items():
            if p["kind"] in ("road","walk","aisle"):
                outside=g.difference(self.site)
                if outside.is_empty:
                    self.assertNotIn(key,fixed_context)
                else:
                    self.assertTrue(fixed_context[key][0].equals(outside))

    def test_bridge(self):
        from shapely.geometry import LineString
        start=self.aisle.centroid
        end=nearest_points(start,self.hq)[1]
        link=LineString([start,end])
        self.add("bridge",LineString([start,link.interpolate(-3)]))
        self.assertTrue(any("3.0 m" in w for w in calculate(self.plan)["warnings"]))
        self.plan.edits.clear()
        self.add("bridge",LineString([start,self.hq.centroid]))
        with self.assertRaisesRegex(ValueError,"enters HQ"):
            calculate(self.plan)

    def test_option_files(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from main import Option, list_options, save_option, HTTPException
        with TemporaryDirectory() as temp, patch("main.OPTIONS",Path(temp)):
            starter=list_options()["starter"]
            measured=calculate(starter)
            self.assertAlmostEqual(measured["metrics"]["gfa"],16428,places=4)
            self.assertIsNone(measured["metrics"]["parking"])
            starter.edits[0].floors=4
            option=Option(name="Garden Court / four floors",plan=starter)
            first=save_option(option)
            second=save_option(option)
            self.assertNotEqual(first["id"],second["id"])
            library=list_options()
            self.assertEqual(len(library["saved"]),2)
            for row in library["saved"]:
                restored=Plan(**row["plan"])
                self.assertEqual(restored,starter)
                self.assertEqual(calculate(restored),calculate(starter))
            self.assertEqual(calculate(library["starter"]),measured)
            option.plan.edits[0].east=300
            with self.assertRaises(HTTPException):
                save_option(option)
            self.assertEqual(len(list_options()["saved"]),2)
