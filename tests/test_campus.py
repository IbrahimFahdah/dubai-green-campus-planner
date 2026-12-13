from pathlib import Path
from io import BytesIO
import unittest
import sys
from shapely.geometry import Polygon
from shapely import union_all

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"planner-api"))
sys.path.insert(0,str(root/"viz-agent"))
from main import calculate,list_options,Option
from sun import weather
from transfer import freeze,restore
from contract import CAMPUS_SCHEMA,EAST_VALIDATOR,read_package
from import_design import prepare

class CampusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=list_options()["starter"]
        cls.model=calculate(cls.plan)["campus"]

    def test_weather_and_shade(self):
        hours,monthly,annual=weather()
        self.assertEqual(len(hours),8760)
        self.assertAlmostEqual(annual,2196.45,places=2)
        self.assertGreater(monthly[11],monthly[6])
        summer=self.model["climate"]
        self.assertAlmostEqual(summer["paths"],53.6,places=1)
        self.assertEqual(summer["pv_kwh"],195611)
        p=self.plan.model_copy(deep=True)
        p.day=355
        winter=calculate(p)["campus"]["climate"]
        self.assertLess(winter["altitude"],summer["altitude"])
        self.assertNotEqual(winter["paths"],summer["paths"])
        p.hour=0
        p.edits=[e for e in p.edits if e.kind!="canopy"]
        night=calculate(p)["campus"]["climate"]
        self.assertIsNone(night["paths"])
        self.assertEqual(night["pv_kwh"],0)

    def test_parking_and_circulation(self):
        def shapes(*kinds):
            return [Polygon(p["ring"]) for p in self.model["parts"] if p["kind"] in kinds]
        stalls=shapes("bay")
        self.assertEqual(len(stalls),47)
        self.assertEqual(len(stalls),self.model["bays"]["civic"])
        self.assertIsNone(calculate(self.plan)["metrics"]["parking"])
        lanes=union_all(shapes("aisle","entry lane","cross lane"),grid_size=.001)
        self.assertEqual(lanes.geom_type,"Polygon")
        for area in (lanes,*shapes("ramp reserve","foot route")):
            self.assertLess(area.intersection(union_all(stalls)).area,.001)
        self.assertTrue(shapes("ramp reserve"))

    def test_lobby_depends_on_landing(self):
        kinds={p["kind"] for p in self.model["parts"]}
        self.assertTrue({"glass","portal","door study","bridge lobby","module","crown","bench","terrace"}<=kinds)
        p=self.plan.model_copy(deep=True)
        p.edits[-1].height=9
        self.assertNotIn("bridge lobby",{x["kind"] for x in calculate(p)["campus"]["parts"]})

    def test_package(self):
        EAST_VALIDATOR.check_schema(CAMPUS_SCHEMA)
        p=self.plan.model_copy(deep=True)
        p.day=355
        p.hour=10
        option=Option(name="Winter",plan=p)
        payload=freeze(option)
        self.assertEqual(restore(payload),option)
        data=read_package(BytesIO(payload))
        self.assertEqual(data["manifest.json"]["schema_version"],"1.6.0")
        job=prepare(BytesIO(payload))
        self.assertEqual(job["climate"]["status"],"screening")
        model=calculate(p)["campus"]
        self.assertEqual(job["visualization"]["sun"],model["climate"]["sun"])
        details=[r for r in job["objects"] if r["kind"]=="detail"]
        for row,part in zip(details,model["parts"],strict=True):
            self.assertEqual(row["meta"]["owner"],part["owner"])
            self.assertEqual(row["high"],part["high"])
            self.assertEqual([tuple(v) for v in row["ring"]],part["ring"])
        link=next(r for r in job["objects"] if r["kind"]=="bridge")
        self.assertEqual(link["meta"]["variant"],"enclosed_glazed")
        self.assertIsNone(link["meta"]["end"]["object_id"])
