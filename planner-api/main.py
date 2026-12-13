"""Phase 2. No generated baseline or fallback coordinates."""
import json
import os
from datetime import datetime, timezone
from uuid import uuid4
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, FiniteFloat
from pyproj import Transformer
from shapely import transform
from shapely.affinity import rotate, scale, translate
from shapely.geometry import Point, Polygon, LineString, mapping
from hq_model import massing
from block_b_model import facade
from garden_court import garden_court
from landings import review
from campus import campus

ROOT = Path(__file__).resolve().parents[1]
OPTIONS = Path(os.environ.get("DEIRA_OPTIONS_DIR", ROOT / "design-options"))
HQ = 23978061
BLOCK_B = 15081215
EAST = 680619106
forward = Transformer.from_crs("OGC:CRS84", "EPSG:32640", always_xy=True)
reverse = Transformer.from_crs("EPSG:32640", "OGC:CRS84", always_xy=True)


def convert(g, transformer):
    return transform(g, transformer.transform, interleaved=False)


def load_context():
    raw = json.loads((ROOT / "data/deira-osm.json").read_text("utf8"))["elements"]
    nodes = {i["id"]: (i["lon"], i["lat"]) for i in raw if i["type"] == "node"}
    result = {}
    for w in raw:
        if w["type"] != "way" or not w.get("tags"):
            continue
        t, key = w["tags"], w["id"]
        road = t.get("highway")
        if key == HQ:
            kind = "hq"
        elif key == EAST:
            kind = "lot"
        elif t.get("building") and t["building"] != "no":
            kind = "context"
        elif road:
            kind = ("walk" if road in ("steps","footway","pedestrian","path","cycleway")
                    else "aisle" if t.get("service") == "parking_aisle" else "road")
        elif t.get("amenity") == "parking":
            kind = "parking"
        elif t.get("leisure") in ("park","garden") or t.get("landuse") == "grass":
            kind = "park"
        else:
            continue
        pts = [nodes[i] for i in w["nodes"]]
        if road:
            g = LineString(pts)
        elif pts[0] == pts[-1] and len(pts) >= 4:
            g = Polygon(pts)
        else:
            continue
        if not g.is_valid:
            continue
        g = convert(g, forward)
        height = t.get("height","").removesuffix(" m")
        result[key] = (g, dict(kind=kind, name=t.get("name:en", t.get("name","")),
                               road=road, category=t.get("service"), version=w["version"],
                               edited=w["timestamp"], height=float(height) if height.replace(".","",1).isdigit() else None))
    # Only this reviewed multipolygon is in scope. Its two ways have no building tags.
    relation = next(r for r in raw if r["type"] == "relation" and r["id"] == BLOCK_B)
    members = {m["role"]: m["ref"] for m in relation["members"]}
    if len(relation["members"]) != 2 or members != {"outer":436235928, "inner":1126667290}:
        raise RuntimeError("Review changed Block B relation")
    rings = {w["id"]: [nodes[n] for n in w["nodes"]] for w in raw
             if w["type"] == "way" and w["id"] in members.values()}
    block = convert(Polygon(rings[members["outer"]], [rings[members["inner"]]]), forward)
    if not block.is_valid or BLOCK_B in result or any(
            m["kind"] in ("hq","context") and g.intersection(block).area > .001
            for g,m in result.values()):
        raise RuntimeError("Invalid or overlapping Block B footprint")
    result[BLOCK_B] = block, dict(kind="block_b", name="DM Block B", height=None,
        version=relation["version"], edited=relation["timestamp"], osm_type="relation")
    for key in (EAST, HQ):
        if key not in result:
            raise RuntimeError(f"Missing mapped feature {key}")
    return {k:v for k,v in result.items() if v[0].distance(result[EAST][0]) < 310}


context = load_context()
# Keep the original snapshot intact. Only the portions outside the redesign
# boundary belong to the fixed network, including roads that cross its edge.
def planning_context():
    site = context[EAST][0]
    for key, (g, meta) in context.items():
        if meta["kind"] in ("road", "walk", "aisle") and g.intersects(site):
            g = g.difference(site)
            if g.is_empty:
                continue
        yield key, (g, meta)


fixed_context = dict(planning_context())
display_roof = max(p["top"] for _,p in massing(context[HQ][0]))
stone_frame = [(g,p["base"],p["top"]) for g,p in facade(context[BLOCK_B][0],display_roof)
               if p["part"] == "stone frame"]
app = FastAPI(title="Deira | Site study")


def feature(key, g, info):
    return dict(type="Feature", id=key, properties=info, geometry=mapping(convert(g, reverse)))


@app.get("/api/context")
def baseline():
    parts = [feature(i, g, props) for i, (g, props) in enumerate(massing(context[HQ][0]))]
    roof = max(p["properties"]["top"] for p in parts)
    block = [feature(i,g,props) for i,(g,props) in enumerate(facade(context[BLOCK_B][0],roof))]
    origin=context[EAST][0].centroid
    scene=[]
    def solid(g,color,low,high):
        def ring(r):
            return [(x-origin.x,y-origin.y) for x,y in r.coords[:-1]]
        scene.append(dict(ring=ring(g.exterior),holes=[ring(r) for r in g.interiors],
                          color=color,low=low,high=high,layer="Context",floor=0,kind="context"))
    for g,p in [*massing(context[HQ][0]),*facade(context[BLOCK_B][0],roof)]:
        solid(g,p["color"],p["base"],p["top"])
    solid(context[EAST][0],"#e3dac3",-.13,-.015)
    for g,m in fixed_context.values():
        if g.distance(origin)>215: continue
        if m["kind"]=="context":
            solid(g,"#b6c3bf",-.10,m["height"] or -.02)
        if m["kind"]=="road":
            for line in getattr(g,"geoms",[g]):
                strip=line.buffer(.35,cap_style="flat")
                if strip.geom_type=="Polygon": solid(strip,"#85918f",-.1,-.025)
    return dict(type="FeatureCollection", hqModel=parts, blockModel=block,scene=scene,
                features=[feature(k,g,p) for k,(g,p) in fixed_context.items()])


class Edit(BaseModel):
    id: str = Field(min_length=1,max_length=80)
    label: str | None = Field(default=None,max_length=100)
    kind: Literal["building","green","canopy","path","bridge"]
    points: list[tuple[FiniteFloat,FiniteFloat]] = Field(min_length=2,max_length=300)
    east: FiniteFloat = 0
    north: FiniteFloat = 0
    angle: FiniteFloat = 0
    factor: FiniteFloat = Field(default=1,gt=0,le=20)
    height: FiniteFloat = Field(gt=0,le=1000)
    floors: int = Field(ge=1,le=200)
    parking_levels: int = Field(default=0,ge=0,le=200)
    spaces_per_floor: int | None = Field(default=None,ge=0)
    width: FiniteFloat = Field(gt=0,le=100)


class Plan(BaseModel):
    day: int = Field(default=172,ge=1,le=365)
    hour: int = Field(default=14,ge=0,le=23)
    lot: int
    edits: list[Edit] = Field(max_length=100)
    levels: Literal[0,1,2]
    surface: int | None = Field(default=None,ge=0)
    per_level: int | None = Field(default=None,ge=0)


def geometry(edit):
    line = edit.kind in ("path","bridge")
    if not line and len(edit.points)<3:
        raise ValueError("Select at least three corners.")
    if any(not (55.30 < x < 55.33 and 25.25 < y < 25.28) for x,y in edit.points):
        raise ValueError("Use points in the Deira study area.")
    g = convert((LineString if line else Polygon)(edit.points), forward)
    if not g.is_valid or not g.is_simple or g.length < .1 or (not line and g.area < .1):
        raise ValueError("Invalid or crossing shape. Redraw it.")
    g = scale(g,edit.factor,edit.factor,origin="centroid")
    g = translate(rotate(g,-edit.angle,origin="centroid"),edit.east,edit.north)
    if not g.is_valid:
        raise ValueError("Invalid transformed geometry.")
    return g


def calculate(plan, *, legacy=False, detailed=True):
    if plan.lot != EAST:
        raise ValueError("Only the parking area east of HQ is available.")
    site = context[plan.lot][0]
    hq = context[HQ][0]
    items, rows, warnings = {}, [], []
    bridges = []
    gross = footprint = green = solar = 0
    podium_area = podium_spaces = 0
    known = True
    for i, e in enumerate(plan.edits,1):
        if e.parking_levels and (e.kind!="building" or e.parking_levels>e.floors):
            raise ValueError("Parking levels must fit within the building's total floors.")
        if e.parking_levels and e.height/e.floors < 2.4:
            raise ValueError("The preview needs at least 2.4 m per floor for vehicle geometry.")
        if not e.parking_levels and e.spaces_per_floor is not None:
            raise ValueError("Select a parking level before entering spaces.")
        if e.id in items:
            raise ValueError("Duplicate design ID.")
        g = geometry(e)
        kind = e.kind
        if g.distance(site)>300:
            raise ValueError("Outside study context.")
        surface = g.buffer(e.width/2,cap_style="flat") if kind in ("path","bridge") else g
        if kind != "bridge" and not site.covers(surface):
            raise ValueError(f"Item {i} extends outside the selected parking outline.")
        if kind == "bridge":
            if not site.covers(Point(g.coords[0])):
                raise ValueError("Start the bridge inside the study outline.")
            if g.intersection(hq).length > .001:
                raise ValueError("Bridge enters HQ. End outside its footprint.")
            gap = Point(g.coords[-1]).distance(hq)
            if not legacy:
                bridges.append((i,e,g,surface))
            else:
                warnings.append(f"Bridge {i} ends {gap:.1f} m from mapped HQ. Landing, clearance and permits unverified.")
        for other, shape in items.values():
            if "bridge" in (other,kind):
                if other == kind and surface.intersection(shape).area > .001:
                    raise ValueError("Overlapping bridge decks.")
                continue
            if "canopy" in (other,kind) and other != kind and "building" not in (other,kind):
                continue
            if shape.intersection(surface).area > .001:
                raise ValueError(f"Item {i} overlaps another design footprint.")
        for key,(fixed,meta) in fixed_context.items():
            layer = meta["kind"]
            if key == BLOCK_B:
                if legacy:
                    continue
                layer = "context"
            if layer not in ("hq","context","road","walk","aisle") or not fixed.intersects(surface):
                continue
            if layer in ("hq","context") and fixed.intersection(surface).area > .001:
                raise ValueError(f"Item {i} overlaps mapped building {key}.")
            if layer == "road" and kind != "bridge":
                raise ValueError(f"Item {i} crosses a fixed road centerline ({key}).")
            if layer in ("walk","aisle","road"):
                if not legacy and kind == "bridge" and layer == "road":
                    warnings.append(f"Bridge {i} crosses {meta['name'] or 'road'} ({key}). Road width and clearance unknown.")
                    continue
                warnings.append(f"Item {i} intersects mapped {layer} {key}. Review access and clearance.")
        items[e.id] = kind,surface
        if kind == "building":
            footprint += g.area
            gross += g.area*e.floors
            podium_area += g.area*e.parking_levels
            if e.parking_levels:
                known &= e.spaces_per_floor is not None
                podium_spaces += e.parking_levels*(e.spaces_per_floor or 0)
        elif kind == "green":
            green += g.area
        elif kind == "canopy":
            solar += g.area
        rows.append(feature(e.id,surface,dict(kind=kind,height=e.height,area=surface.area,
                            podium_height=e.height*e.parking_levels/e.floors,
                            length=g.length if kind in ("path","bridge") else None,
                            centerline=mapping(convert(g,reverse)) if kind in ("path","bridge") else None)))
    # Evaluate after all edits so office changes and edit order cannot leave stale targets.
    reviews = []
    for i,e,g,surface in bridges:
        start, end = Point(g.coords[0]), Point(g.coords[-1])
        buildings = [(shape.exterior.distance(start),key) for key,(kind,shape) in items.items()
                     if kind == "building"]
        distance, office = min(buildings, default=(float("inf"),None))
        origin = f"{distance:.2f} m from {office}" if office else "no proposed building"
        gaps = {key: end.distance(context[key][0].exterior) for key in (HQ,BLOCK_B)}
        target = min(gaps,key=gaps.get)
        props = rows[i-1]["properties"]
        props["start_target"] = office if distance <= .001 else None
        props["end_target"] = target if gaps[target] <= .001 else None
        building = next((b for b in plan.edits if b.id == props["start_target"]), None)
        name = "DM Block B" if target == BLOCK_B else "HQ"
        checks = review(e, g, surface, building, items[office][1] if building else None,
                        (name,context[target][0]) if props["end_target"] else None,
                        stone_frame if props["end_target"] == BLOCK_B else None, fixed_context)
        reviews.append(dict(number=i, checks=checks))
        warnings.append(f"Bridge {i} study ({g.length:.2f} m). Start {origin}. "
                        f"End {gaps[BLOCK_B]:.2f} m from DM Block B, {gaps[HQ]:.1f} m from mapped HQ. "
                        "Plan distances only. Levels, attachment, clearance and permits unverified.")
        for distance,key in buildings:
            if surface.intersection(items[key][1]).area > .001:
                warnings.append(f"Bridge {i} overlaps {key} in plan. Review alignment.")
            elif distance <= .001 and e.height > next(b.height for b in plan.edits if b.id==key):
                warnings.append(f"Bridge {i} is above {key}. Review deck level.")
    parking = None
    if known and plan.surface is not None and (not plan.levels or plan.per_level is not None):
        parking = plan.surface + plan.levels*(plan.per_level or 0) + podium_spaces
    detail=None
    if detailed and not legacy:
        masses=[(context[k][0],0,display_roof) for k in (HQ,BLOCK_B)]
        masses.extend((g,0,m["height"]) for g,m in fixed_context.values()
                      if m["kind"]=="context" and m["height"] and g.distance(site)<150)
        masses.extend((s,0,e.height) for e in plan.edits for kind,s in [items[e.id]] if kind=="building")
        detail=campus(plan,items,rows,{e.id:g for _,e,g,_ in bridges},site,masses,reverse)
    return dict(features=rows,warnings=warnings,bridge_reviews=reviews,campus=detail,metrics=dict(area=site.area,footprint=footprint,
                podium_area=podium_area,program_area=gross-podium_area,
                gfa=gross,far=gross/site.area,landscape=100*green/site.area,solar=solar,parking=parking))


@app.post("/api/measure")
def measure(plan: Plan):
    try:
        result=calculate(plan)
        detail=result["campus"]
        origin=context[EAST][0].centroid
        def world(ring):
            return [reverse.transform(origin.x+x,origin.y+y) for x,y in ring]
        overlay=[]
        for p in detail["parts"]:
            if p["kind"] in ("landing","bridge lobby","entrance","bench","bay","aisle","stripe","entry lane","foot route","cross lane",
                              "ramp reserve","module","crown","car","rib","awning","terrace") and (
                    p["layer"]!="Parking" or p["floor"]==1):
                r=world(p["ring"])
                overlay.append(dict(type="Feature",geometry=dict(type="Polygon",coordinates=[r+[r[0]]]),
                                    properties=dict(color=p["color"],layer=p["layer"])))
        for rings in detail.pop("shadow"):
            overlay.append(dict(type="Feature",geometry=dict(type="Polygon",coordinates=list(map(world,rings))),
                                properties=dict(color="#1a394a",layer="Shadows")))
        detail["overlay"]=overlay
        return result
    except ValueError as error:
        raise HTTPException(422,str(error)) from error


class Option(BaseModel):
    name: str = Field(min_length=1, max_length=80, pattern=r"\S")
    plan: Plan


@app.get("/api/options")
def list_options():
    saved, unreadable = [], 0
    for path in OPTIONS.glob("*.json"):
        try:
            row = json.loads(path.read_text("utf8"))
            if row["version"] != 1 or row["id"] != path.stem:
                raise ValueError("Incompatible file")
            option = Option.model_validate(row)
            if option.plan.lot != EAST or not isinstance(row["saved"], str):
                raise ValueError("Wrong site or missing timestamp")
            saved.append(row)
        except (OSError, ValueError, TypeError, KeyError):
            unreadable += 1
    return dict(starter=Plan(**garden_court(context[EAST][0], reverse, context[BLOCK_B][0])),
                saved=sorted(saved, key=lambda r:r["saved"], reverse=True),
                unreadable=unreadable)


@app.post("/api/options", status_code=201)
def save_option(option: Option):
    # Always create a separate snapshot. No user-entered name becomes a path.
    measure(option.plan)
    key = uuid4().hex
    row = dict(version=1, id=key, saved=datetime.now(timezone.utc).isoformat(),
               name=option.name.strip(), plan=option.plan.model_dump())
    try:
        OPTIONS.mkdir(parents=True, exist_ok=True)
        temp = OPTIONS / (key + ".tmp")
        with temp.open("x", encoding="utf8") as stream:
            json.dump(row, stream, ensure_ascii=False, indent=2)
        temp.rename(OPTIONS / (key + ".json"))
    except OSError as exc:
        raise HTTPException(500, "Could not write the design option. Check folder access.") from exc
    return row


import sys
sys.path.insert(0, str(ROOT))
from transfer import register
register(app, Option)

if (ROOT/"planner-ui/dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT/"planner-ui/dist",html=True))
