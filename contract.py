"""Read a design ZIP without extracting files or changing its geometry."""
import json
import math
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from jsonschema import Draft202012Validator, FormatChecker
from pyproj import Transformer
from shapely.geometry import Point, Polygon, shape
from shapely import transform

ROOT = Path(__file__).resolve().parent
SCHEMA = json.loads((ROOT / "schemas/1.0.0/package.schema.json").read_text("utf8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
EAST_SCHEMA = json.loads((ROOT / "schemas/1.1.0/package.schema.json").read_text("utf8"))
EAST_VALIDATOR = Draft202012Validator(EAST_SCHEMA, format_checker=FormatChecker())
PARKING_SCHEMA = json.loads((ROOT/"schemas/1.2.0/package.schema.json").read_text("utf8"))
BLOCK_SCHEMA = json.loads((ROOT/"schemas/1.3.0/package.schema.json").read_text("utf8"))
ROOF_SCHEMA = json.loads((ROOT/"schemas/1.4.0/package.schema.json").read_text("utf8"))
FACADE_SCHEMA = json.loads((ROOT/"schemas/1.5.0/package.schema.json").read_text("utf8"))
CAMPUS_SCHEMA = json.loads((ROOT/"schemas/1.6.0/package.schema.json").read_text("utf8"))
EAST_VERSIONS = {"1.6.0":Draft202012Validator(CAMPUS_SCHEMA,format_checker=FormatChecker()),
                 "1.5.0":Draft202012Validator(FACADE_SCHEMA,format_checker=FormatChecker()),
                 "1.4.0":Draft202012Validator(ROOF_SCHEMA,format_checker=FormatChecker()),
                 "1.3.0":Draft202012Validator(BLOCK_SCHEMA,format_checker=FormatChecker()),
                 "1.1.0":EAST_VALIDATOR,
                 "1.2.0":Draft202012Validator(PARKING_SCHEMA,format_checker=FormatChecker())}


def digest(data):
    manifest = data["manifest.json"].copy()
    manifest.pop("content_sha256", None)
    canonical = json.dumps({**data, "manifest.json":manifest}, sort_keys=True,
                           separators=(",", ":"), allow_nan=False)
    return sha256(canonical.encode()).hexdigest()
PROJECT = Transformer.from_crs("OGC:CRS84", "EPSG:32640", always_xy=True)
TOLERANCE_M = 0.001


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key {key}")
        result[key] = value
    return result


def finite(value):
    number = float(value)
    require(math.isfinite(number), "Non-finite number")
    return number


def read_package(path):
    with ZipFile(path) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "Duplicate ZIP entry")
        require(sum(i.file_size for i in archive.infolist()) <= 64 * 1024**2,
                "Package exceeds Phase 0 reader limit")
        data = {name: json.loads(archive.read(name).decode("utf8"), object_pairs_hook=unique,
                                 parse_float=finite, parse_constant=finite)
                for name in names if name != "massing.glb"}
    manifest = data.get("manifest.json")
    version = manifest.get("schema_version") if isinstance(manifest,dict) else None
    validator = EAST_VERSIONS.get(str(version),VALIDATOR)
    validator.validate(data)
    if version in EAST_VERSIONS:
        require(digest(data)==manifest["content_sha256"],"Package content checksum mismatch")
    check_design(data)
    return data


def features(data):
    for name, layer in data.items():
        if name.endswith(".geojson"):
            yield from layer["features"]


def metric_geometry(feature):
    return transform(shape(feature["geometry"]), PROJECT.transform, interleaved=False)


def check_design(data):
    manifest = data["manifest.json"]
    sources = {source["id"] for source in manifest["sources"]}
    require(len(sources) == len(manifest["sources"]), "Duplicate source")
    objects = {}
    shapes = {}
    headquarters = []
    for feature in features(data):
        key, props, geom = feature["id"], feature["properties"], feature["geometry"]
        require(key not in objects, f"Duplicate ID {key}")
        require(props["source_id"] in sources, f"Unknown source for {key}")
        require(not manifest["synthetic"] or props["assumed"], f"Missing assumption flag {key}")
        if geom["type"] == "Polygon":
            require(all(ring[0] == ring[-1] for ring in geom["coordinates"]), f"Open ring {key}")
        projected = metric_geometry(feature)
        mapped_line = props["kind"] == "road" and manifest["schema_version"] in EAST_VERSIONS
        require(projected.is_valid and (projected.is_simple or mapped_line) and not projected.is_empty,
                f"Invalid geometry {key}")
        objects[key], shapes[key] = props, projected
        if props["kind"] == "headquarters":
            headquarters.append(props)

    params = data["parameters.json"]
    if manifest["schema_version"] in EAST_VERSIONS:
        parts = [p for p in objects.values() if p["kind"] == "hq_part"]
        require(parts and max(p["base_z_m"]+p["height_m"] for p in parts)
                == params["headquarters_reference_height_m"], "Missing or inconsistent HQ massing")
        require(params["height_status"] == "unverified","No verified legal height in this snapshot")
        edits = params["editor_plan"]["edits"]
        kinds = {"green":"planting", "canopy":"solar_canopy"}
        expected = {e["id"]:kinds.get(e["kind"],e["kind"]) for e in edits}
        require(len(expected)==len(edits) and expected=={k:p["kind"] for k,p in objects.items()
                if p["kind"] in ("building","planting","solar_canopy","path","bridge")},
                "Proposal IDs or layers disagree with plan")
        if manifest["schema_version"]=="1.6.0":
            from collections import defaultdict
            by_owner=defaultdict(set)
            for part in data["visualization.json"]["parts"]:
                polygon=Polygon(part["ring"])
                require(part["owner"] in expected and part["low"]<part["high"] and
                        polygon.is_valid and polygon.area>0,"Invalid campus solid")
                by_owner[part["owner"]].add(part["kind"])
            for key,kind in expected.items():
                required={"building":{"floor","roof"},"bridge":{"glass","deck","lid","rib"},
                          "solar_canopy":{"shade"},"planting":{"garden"},"path":{"paving"}}[kind]
                require(required<=by_owner[key],"Missing proposal details for "+key)
            require(abs(sum(v*v for v in data["visualization.json"]["sun"])-1)<.00001,"Invalid sun")
        if manifest["schema_version"] in ("1.3.0","1.4.0","1.5.0","1.6.0"):
            blocks = [k for k,p in objects.items() if p["kind"]=="block_b"]
            require(blocks == ["osm-relation-15081215"], "Expected one Block B relation")
            block = blocks[0]
            roof = manifest["schema_version"]!="1.3.0"
            expected_height = params["headquarters_reference_height_m"] if roof else None
            require(not roof or objects[block]["assumed"], "Block B height is estimated")
            require(len(shapes[block].interiors)==1 and objects[block]["height_m"] == expected_height
                    and objects[block]["floors"] is None and objects[block]["base_z_m"]==0,
                    "Invalid Block B opening, height or levels")
        if manifest["schema_version"] in ("1.5.0","1.6.0"):
            envelope = shapes[block].buffer(TOLERANCE_M)
            panels = [(shapes[k],p) for k,p in objects.items() if p["kind"]=="block_b_part"]
            require(panels and {"stone frame","recess glazing","upper window","ribbon glazing"}
                    <= {p["part"] for _,p in panels}, "Missing Block B facade")
            require(all(p["assumed"] and p["base_z_m"]>=0 and envelope.covers(g)
                        for g,p in panels) and
                    abs(max(p["base_z_m"]+p["height_m"] for _,p in panels)-expected_height)
                    <= TOLERANCE_M, "Invalid Block B component")
        if manifest["schema_version"]!="1.1.0":
            for edit in edits:
                p=objects[edit["id"]]
                n=edit["parking_levels"]
                require(n or edit["spaces_per_floor"] is None,"Spaces without parking levels")
                if p["kind"]!="building":
                    require(n==0,"Parking requires a building")
                    continue
                require(all(p[k]==edit.get(k) for k in ("floors","parking_levels","spaces_per_floor"))
                        and n<=p["floors"] and (not n or p["height_m"]/p["floors"]>=2.4),
                        "Inconsistent parking levels")
    require(len(headquarters) == 1 and headquarters[0]["height_m"] ==
            params["headquarters_reference_height_m"], "HQ reference mismatch")
    limit = params["verified_max_permitted_height_m"]
    source = params["height_source_id"]
    if params["height_status"] == "unverified":
        require(limit is None and source is None, "Unverified height must be null")
    else:
        require(not manifest["synthetic"] and limit is not None and source in sources,
                "Unsupported verified height")

    for name in ("metrics.json", "climate.json"):
        block = data[name]
        calculated = block["status"] != "not_calculated"
        require(bool(block["results"]) == calculated, f"Inconsistent results in {name}")
        require(all(row["source_id"] in sources for row in block["results"]), "Unknown result source")
        if name == "climate.json":
            weather = block["weather_source_id"]
            require(weather in sources if calculated else weather is None, "Invalid weather source")

    for key, props in objects.items():
        if props["kind"] != "bridge":
            continue
        if props["start"]["object_id"] is not None:
            require(props["start"]["object_id"] != props["end"]["object_id"], "Same bridge anchor")
        for index, end in [(0, "start"), (-1, "end")]:
            anchor = props[end]
            target = anchor["object_id"]
            point = Point(*PROJECT.transform(*anchor["position"]))
            contact = anchor.get("plan_target_id")
            if contact is not None:
                allowed = ("building",) if index==0 else ("headquarters","block_b")
                require(objects.get(contact,{}).get("kind") in allowed and
                        point.distance(shapes[contact].exterior) <= TOLERANCE_M,
                        f"Disconnected plan contact {key} {end}")
            if target is None:
                require(point.distance(Point(shapes[key].coords[index])) <= TOLERANCE_M,
                        f"Misplaced study endpoint {key} {end}")
                continue
            require(objects.get(target, {}).get("kind") in ("building", "headquarters", "neighbor"),
                    f"Invalid bridge target {target}")
            require(point.distance(Point(shapes[key].coords[index])) <= TOLERANCE_M and
                    point.distance(shapes[target].boundary) <= TOLERANCE_M,
                    f"Disconnected bridge {key} {end}")
            base = objects[target]["base_z_m"]
            require(base <= anchor["deck_z_m"] <= base + objects[target]["height_m"],
                    f"Deck outside envelope {key}")


if __name__ == "__main__":
    import sys
    package = read_package(sys.argv[1])
    print("Validated", package["manifest.json"]["scenario_id"], len(list(features(package))), "features")
