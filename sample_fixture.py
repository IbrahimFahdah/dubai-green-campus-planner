"""Rebuild the fictional test fixture from local metre offsets."""
import json
from zipfile import ZipFile, ZipInfo

from contract import PROJECT, ROOT, SCHEMA, read_package

SAMPLE = ROOT / "sample-data/synthetic.zip"
STAMP = "2026-12-13T00:00:00Z"


def xy(x, y):
    return [round(v, 10) for v in PROJECT.transform(500000 + x, 2800000 + y, direction="INVERSE")]


def rectangle(x, y, w, h):
    return [[xy(x, y), xy(x+w, y), xy(x+w, y+h), xy(x, y+h), xy(x, y)]]


def build():
    data = {name: dict(type="FeatureCollection", features=[])
            for name in SCHEMA["required"] if name.endswith(".geojson")}

    def add(layer, key, kind, coords, **props):
        geometry = "LineString" if layer in ("roads", "connections") else "Polygon"
        data[layer + ".geojson"]["features"].append(dict(
            type="Feature", id=key, geometry=dict(type=geometry, coordinates=coords),
            properties=dict(kind=kind, source_id="fixture", assumed=True, **props)))

    data["manifest.json"] = dict(schema_version="1.0.0", scenario_id="synthetic-01",
        revision=1, created_at=STAMP, exported_at=STAMP, synthetic=True,
        geometry_crs="OGC:CRS84", metric_crs="EPSG:32640", vertical_datum="local_ground_zero",
        length_unit="m", sources=[dict(id="fixture", description="Fictional test grid, no site evidence",
                                      captured_at=STAMP, uncertainty_m=None)])
    add("site", "s1", "site", rectangle(0, 0, 80, 60))
    add("context", "hq", "headquarters", rectangle(110, 10, 30, 40),
        height_m=20, base_z_m=0, floors=5, material_hint="stone")
    add("roads", "r1", "road", [xy(95, -10), xy(95, 70)], width_m=12, fixed=True, surface_z_m=0)
    footprint = rectangle(40, 20, 30, 20)
    add("buildings", "b1", "building", footprint, height_m=12, base_z_m=0, floors=3,
        material_hint="glass")
    add("landuse", "u1", "program", footprint, use="office", environment="indoor_conditioned")
    add("landscape", "p1", "planting", rectangle(5, 10, 25, 40), planting_type="dry garden")
    add("landscape", "pv1", "solar_canopy", rectangle(40, 45, 20, 6),
        height_m=0.3, base_z_m=4, material_hint="photovoltaic")
    a, b = xy(70, 30), xy(110, 30)
    add("connections", "c1", "bridge", [a, b], width_m=4, variant="enclosed",
        start=dict(object_id="b1", position=a, deck_z_m=8),
        end=dict(object_id="hq", position=b, deck_z_m=8),
        material_hint="glass", attachment_status="unverified")
    data["parameters.json"] = dict(headquarters_reference_height_m=20,
        verified_max_permitted_height_m=None, height_status="unverified", height_source_id=None,
        parking_strategy="undecided", assumptions=["All geometry is fictional. No approvals."])
    data["metrics.json"] = dict(status="not_calculated", results=[])
    data["climate.json"] = dict(status="not_calculated", results=[], weather_source_id=None,
                                limitations=["No weather data or analysis."])
    data["visualization.json"] = dict(origin=xy(0, 0), axes="east_north_up",
        label="Conceptual AI-generated visualization — not a surveyed or approved proposal")
    return data


def write(path, data):
    with ZipFile(path, "w") as archive:
        for name, content in data.items():
            archive.writestr(ZipInfo(name), json.dumps(content, indent=2, allow_nan=False))


if __name__ == "__main__":
    SAMPLE.parent.mkdir(exist_ok=True)
    write(SAMPLE, build())
    read_package(SAMPLE)
    print(SAMPLE)
