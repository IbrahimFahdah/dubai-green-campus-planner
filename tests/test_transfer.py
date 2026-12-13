from pathlib import Path
import sys
from io import BytesIO
import json
from zipfile import ZipFile
import unittest

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"planner-api"))
sys.path.insert(0,str(root/"viz-agent"))
from main import Option, list_options, calculate
from transfer import freeze, restore
from contract import read_package, EAST_VALIDATOR, EAST_SCHEMA, digest
from import_design import prepare
from jsonschema import ValidationError
from fastapi import HTTPException


def repack(data):
    buf=BytesIO()
    with ZipFile(buf,"w") as z:
        for key,value in data.items():
            z.writestr(key,json.dumps(value))
    return buf.getvalue()


class TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.option=Option(name="Garden Court",plan=list_options()["starter"])
        cls.payload=freeze(cls.option)

    def test_block_b_crossing(self):
        from main import BLOCK_B, HQ, context, geometry
        from shapely.geometry import Point, Polygon
        from shapely.ops import unary_union
        from contract import BLOCK_SCHEMA, ROOF_SCHEMA
        EAST_VALIDATOR.check_schema(ROOF_SCHEMA)
        EAST_VALIDATOR.check_schema(BLOCK_SCHEMA)
        block,meta = context[BLOCK_B]
        self.assertIsNone(meta["height"])
        self.assertFalse({436235928,1126667290}.intersection(context))
        self.assertEqual(len(block.interiors),1)
        self.assertAlmostEqual(block.area,1702.63,places=2)
        plan = self.option.plan.model_copy(deep=True)
        line = geometry(plan.edits[-1])
        self.assertAlmostEqual(line.length,19.32,places=2)
        deck = line.buffer(2,cap_style="flat")
        office = geometry(plan.edits[0])
        for footprint in (office,block):
            self.assertLess(deck.intersection(footprint).area,.001)
            self.assertAlmostEqual(deck.boundary.intersection(footprint.exterior.buffer(.00001)).length,4,places=3)
        self.assertTrue(deck.disjoint(context[HQ][0]))
        self.assertEqual([k for k,(g,m) in context.items() if m["kind"]=="road"
                          and deck.intersects(g) and m["name"]=="19b Street"],[139639889])
        job = prepare(BytesIO(self.payload))
        objects = {o["id"]:o for o in job["objects"]}
        key = "osm-relation-15081215"
        mesh = objects[key]
        roof = max(o["high"] for o in job["objects"] if o["kind"]=="hq_part")
        self.assertGreater(roof,0)
        self.assertEqual(mesh["high"],roof)
        self.assertTrue(mesh["meta"]["assumed"])
        self.assertIsNone(mesh["meta"]["floors"])
        faces = unary_union([Polygon([mesh["ring"][i] for i in face]) for face in mesh["faces"]])
        self.assertEqual(len(faces.interiors),1)
        self.assertAlmostEqual(faces.area,block.area,places=4)
        link = objects["link"]
        self.assertEqual(link["meta"]["start"]["plan_target_id"],"offices")
        self.assertEqual(link["meta"]["end"]["plan_target_id"],key)
        self.assertIsNone(link["meta"]["end"]["object_id"])
        self.assertLess(Point(link["alignment"][-1]).distance(faces.exterior),.001)
        plan.edits[0].factor = .9
        self.assertIsNone(calculate(plan)["features"][-1]["properties"]["start_target"])
        # Translate the deck into the mapped facade.
        plan.edits[-1].east = -1
        with self.assertRaisesRegex(ValueError,"15081215"):
            calculate(plan)

    def test_landing_review(self):
        plan = self.option.plan.model_copy(deep=True)
        def checks():
            return calculate(plan)["bridge_reviews"][0]["checks"]
        original = checks()
        for side in ("Start","End"):
            self.assertIn("Full 4.00 m", original[side])
        self.assertIn("matches floor 3", original["Start"])
        self.assertIn("unknown", original["End"])
        self.assertIn("solid stone", original["Facade"])
        self.assertIn("13.17 m", original["19b Street · 139639889"])
        job = prepare(BytesIO(self.payload))
        for message in original.values():
            self.assertTrue(any(message in line for line in job["warnings"]))
        office, link = plan.edits[0], plan.edits[-1]
        link.height = 9
        self.assertIn("+1.000 m", checks()["Start"])
        self.assertIn("No modeled stone", checks()["Facade"])
        link.height = office.height
        self.assertIn("at or above roof", checks()["Start"])
        link.height = 8
        office.parking_levels = 3
        self.assertIn("(parking,", checks()["Start"])
        office.factor = .9
        self.assertIn("No proposed building", checks()["Start"])
        link.factor = .8
        self.assertNotIn("Facade", checks())
        self.assertIn("No HQ", checks()["End"])

    def test_oblique_end_and_archived_warnings(self):
        from main import geometry
        from landings import contact, end_cut
        from transfer import documents
        from shapely.geometry import LineString
        plan = self.option.plan
        route = geometry(plan.edits[-1])
        chord = LineString([route.coords[0], route.coords[-1]])
        cut = end_cut(chord, 4, True)
        self.assertIn("does not align", contact(cut, geometry(plan.edits[0])))
        old = documents(self.option,"2026-12-13T00:00:00+04:00","1.5.0",include_review=False)
        self.assertEqual(restore(repack(old)),self.option)
        old["parameters.json"]["warnings"].append("Verified access")
        old["manifest.json"]["content_sha256"] = digest(old)
        with self.assertRaises(ValueError):
            restore(repack(old))

    def test_photo_facade(self):
        from main import baseline, geometry
        from contract import FACADE_SCHEMA, metric_geometry
        from shapely.geometry import Point
        EAST_VALIDATOR.check_schema(FACADE_SCHEMA)
        model = baseline()["blockModel"]
        job = prepare(BytesIO(self.payload))
        rows = [o for o in job["objects"] if o["kind"]=="block_b_part"]
        envelope = next(o for o in job["objects"] if o["kind"]=="block_b")
        self.assertTrue(envelope["reference"])
        self.assertEqual(sum(o["meta"]["part"]=="upper window" for o in rows),96)
        self.assertEqual(sum(o["meta"]["part"]=="recess glazing" for o in rows),2)
        self.assertEqual(sum(o["meta"]["part"]=="ribbon glazing" for o in rows),10)
        self.assertEqual(max(o["high"] for o in rows),envelope["high"])
        link = self.option.plan.edits[-1]
        end = Point(geometry(link).coords[-1])
        contacts = []
        for component,row in zip(model,rows,strict=True):
            p = component["properties"]
            shape = metric_geometry(component)
            self.assertAlmostEqual(shape.area,row["area"],places=4)
            self.assertAlmostEqual(p["top"],row["high"])
            self.assertAlmostEqual(p["base"],row["low"])
            self.assertEqual(p["color"],row["meta"]["material_hint"])
            if p["base"]<=link.height<=p["top"] and end.distance(shape)<.001:
                contacts.append(p["part"])
        self.assertEqual(contacts,["stone frame"])

    def test_legacy_snapshots(self):
        from transfer import documents
        simple = documents(self.option,"2026-12-13T00:00:00+04:00","1.4.0")
        self.assertEqual(restore(repack(simple)),self.option)
        old = documents(self.option,"2026-12-13T00:00:00+04:00","1.3.0")
        self.assertEqual(restore(repack(old)),self.option)
        block = next(o for o in prepare(BytesIO(repack(old)))["objects"] if o["kind"]=="block_b")
        self.assertEqual(block["high"],0)
        for version in ("1.1.0","1.2.0"):
            option = self.option.model_copy(deep=True)
            if version=="1.1.0":
                option.plan.edits[1].parking_levels=0
            data = documents(option,"2026-12-13T00:00:00+04:00",version)
            self.assertFalse(any(f["properties"]["kind"]=="block_b"
                                 for f in data["context.geojson"]["features"]))
            self.assertEqual(restore(repack(data)),option)

    def test_measured_handoff(self):
        EAST_VALIDATOR.check_schema(EAST_SCHEMA)
        modified=self.option.model_copy(deep=True)
        floors=modified.plan.edits[0]
        floors.height=17
        floors.floors=4
        floors.factor=.9
        floors.angle=1
        payload=freeze(modified)
        restored=restore(payload)
        self.assertEqual(restored,modified)
        self.assertEqual(calculate(restored.plan),calculate(modified.plan))
        job=prepare(BytesIO(payload))
        objects={row["id"]:row for row in job["objects"]}
        self.assertEqual(objects["offices"]["high"],17)
        self.assertEqual(objects["offices"]["meta"]["floors"],4)
        self.assertEqual(objects["link"]["high"],8)
        self.assertIsNone(objects["link"]["meta"]["end"]["object_id"])
        self.assertEqual(objects["link"]["meta"]["width_m"],4)
        self.assertAlmostEqual(objects["offices"]["area"],1728*.9**2,places=4)
        self.assertTrue(any(row["kind"]=="hq_part" for row in objects.values()))
        self.assertTrue(all(row["meta"]["width_m"] is None for row in objects.values() if row["kind"]=="road"))

    def test_rejections(self):
        for field in ("layer","version","geometry","missing","checksum","drift"):
            with self.subTest(field=field):
                data=read_package(BytesIO(self.payload))
                buildings=data["buildings.geojson"]["features"]
                if field=="layer":
                    del data["roads.geojson"]
                if field=="version":
                    data["manifest.json"]["schema_version"]="3.0.0"
                if field=="geometry":
                    buildings[0]["geometry"]["coordinates"][0].pop()
                if field=="missing":
                    buildings.pop()
                if field in ("checksum","drift"):
                    buildings[0]["properties"]["height_m"]+=1
                if field!="checksum":
                    data["manifest.json"]["content_sha256"]=digest(data)
                with self.assertRaises((ValueError,ValidationError)):
                    restore(repack(data))

    def test_blank_site(self):
        plan=self.option.model_copy(deep=True)
        plan.plan.edits=[]
        with self.assertRaises(HTTPException):
            freeze(plan)

    def test_parking(self):
        from contract import PARKING_SCHEMA
        EAST_VALIDATOR.check_schema(PARKING_SCHEMA)
        option=self.option.model_copy(deep=True)
        p=option.plan
        civic=next(e for e in p.edits if e.id=="civic")
        self.assertEqual(civic.parking_levels,1)
        m=calculate(p)["metrics"]
        self.assertAlmostEqual(m["podium_area"],2064,places=4)
        self.assertAlmostEqual(m["program_area"],14364,places=4)
        self.assertIsNone(m["parking"])
        civic.parking_levels=2
        civic.spaces_per_floor=27
        p.surface=4
        p.per_level=36
        payload=freeze(option)
        m=calculate(restore(payload).plan)["metrics"]
        self.assertEqual(m["parking"],94)
        self.assertAlmostEqual(m["gfa"],16428,places=4)
        row=next(r for r in prepare(BytesIO(payload))["objects"] if r["id"]=="civic")
        self.assertEqual(row["meta"]["parking_levels"],2)
        self.assertGreater(len(row["bays"]),0)
        civic.parking_levels=4
        with self.assertRaises(ValueError):
            calculate(p)
