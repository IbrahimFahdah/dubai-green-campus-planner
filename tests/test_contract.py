import runpy
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from jsonschema import ValidationError
from shapely.affinity import translate

from contract import PROJECT, ROOT, SCHEMA, VALIDATOR, read_package
from sample_fixture import SAMPLE, build, write

planner, visualization = [runpy.run_path(str(ROOT / folder / "reader.py"))["load"]
                          for folder in ("planner-api", "viz-agent")]


class ContractTests(unittest.TestCase):
    def test_schema_and_fixture(self):
        VALIDATOR.check_schema(SCHEMA)
        self.assertEqual(read_package(SAMPLE), build())
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.zip"
            write(path, build())
            self.assertEqual(path.read_bytes(), SAMPLE.read_bytes())
            with ZipFile(path, "a") as archive:
                archive.writestr("massing.glb", b"opaque")
            self.assertEqual(read_package(path), build())

    def test_both_readers(self):
        data, world = planner(SAMPLE)
        copy, local = visualization(SAMPLE)
        self.assertEqual(copy, data)
        self.assertEqual(world.keys(), local.keys())
        self.assertEqual(len(world), 8)
        origin = data["visualization.json"]["origin"]
        east, north = PROJECT.transform(*origin)
        self.assertAlmostEqual(origin[0], 57, places=8)
        self.assertAlmostEqual(east, 500000, places=3)
        self.assertAlmostEqual(north, 2800000, places=3)
        for key, geometry in local.items():
            self.assertTrue(translate(geometry, east, north).equals_exact(world[key], 0.001))
        self.assertAlmostEqual(local["b1"].area, 600, delta=0.01)
        self.assertAlmostEqual(local["c1"].length, 40, delta=0.001)
        for actual, expected in zip(local["c1"].coords, [(70, 30), (110, 30)]):
            for x, y in zip(actual, expected):
                self.assertAlmostEqual(x, y, delta=0.001)
        print(f"Both readers agree on {len(world)} features. Synthetic building "
              f"{local['b1'].area:.2f} m^2, bridge {local['c1'].length:.3f} m.")

    def reject(self, data):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.zip"
            write(path, data)
            for load in (planner, visualization):
                with self.subTest(reader=load.__code__.co_filename):
                    with self.assertRaises((ValidationError, ValueError)):
                        load(path)

    def test_missing_members(self):
        for name in SCHEMA["required"]:
            with self.subTest(name=name):
                data = build()
                del data[name]
                self.reject(data)

    def test_invalid_fields(self):
        for path, value in [
            ("manifest.json/schema_version", "2.0.0"),
            ("manifest.json/metric_crs", "EPSG:4326"),
            ("manifest.json/exported_at", "invalid"),
            ("roads.geojson/features/0/properties/width_m", 0),
            ("site.geojson/features/0/id", "b1"),
            ("buildings.geojson/features/0/properties/source_id", "unknown"),
            ("context.geojson/features/0/properties/assumed", False),
            ("parameters.json/verified_max_permitted_height_m", 20),
            ("parameters.json/headquarters_reference_height_m", 21),
            ("climate.json/status", "simulation"),
            ("connections.geojson/features/0/properties/end/object_id", "missing"),
            ("connections.geojson/features/0/properties/start/deck_z_m", 40),
            ("connections.geojson/features/0/geometry/coordinates/0", [57, 25]),
            ("site.geojson/features/0/geometry/coordinates/0/0", [57, 25]),
            ("site.geojson/features/0/geometry/coordinates/0",
             [[57,25], [58,26], [57,26], [58,25], [57,25]]),
        ]:
            with self.subTest(path=path):
                data = node = build()
                *keys, last = path.split("/")
                for key in keys:
                    node = node[int(key) if key.isdigit() else key]
                node[int(last) if last.isdigit() else last] = value
                self.reject(data)
