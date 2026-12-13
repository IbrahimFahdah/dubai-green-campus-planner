"""Freeze the measured east-lot plan. The visualizer needs only the resulting ZIP."""
import io
import json
import sun
from datetime import datetime, timezone
from hashlib import sha256
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import APIRouter, HTTPException, Request, Response
from jsonschema import ValidationError
from zipfile import BadZipFile

from contract import EAST_SCHEMA, digest, read_package
from hq_model import massing
from block_b_model import facade

router = APIRouter()


def documents(option, timestamp, version="1.6.0", *, include_review=True):
    from main import EAST, HQ, BLOCK_B, fixed_context, feature, measure, calculate, reverse

    plan = option.plan
    if not plan.edits:
        raise HTTPException(422, "Add a proposal before exporting.")
    legacy = version in ("1.1.0","1.2.0")
    detailed = version=="1.6.0"
    result = calculate(plan,legacy=legacy,detailed=detailed)
    raw = plan.model_dump(mode="json")
    if not detailed:
        raw.pop("day")
        raw.pop("hour")
    if version=="1.1.0":
        for edit in raw["edits"]:
            if edit.pop("parking_levels") or edit.pop("spaces_per_floor") is not None:
                raise ValueError("Parking floors require version 1.2.0")
        for key in ("podium_area","program_area"):
            result["metrics"].pop(key)
    scenario = sha256(json.dumps([option.name,raw], sort_keys=True).encode()).hexdigest()[:24]
    data = {k:dict(type="FeatureCollection",features=[]) for k in EAST_SCHEMA["required"]
            if k.endswith(".geojson")}

    def add(layer, key, geom, kind, source="proposal", **attributes):
        props = dict(kind=kind,source_id=source,assumed=source!="osm",**attributes)
        data[layer+".geojson"]["features"].append(dict(type="Feature",id=key,
                                                       geometry=geom,properties=props))

    def source(key, description, date=timestamp):
        return dict(id=key,description=description,captured_at=date,uncertainty_m=None)

    data["manifest.json"] = dict(schema_version=version,name=option.name,scenario_id=scenario,
        revision=1,created_at=timestamp,exported_at=timestamp,synthetic=False,
        geometry_crs="OGC:CRS84",metric_crs="EPSG:32640",vertical_datum="local_ground_zero",
        length_unit="m", sources=[
        source("osm","© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright • way IDs in osm-*; internal routes removed for planning","2026-12-13T00:00:00+04:00"),
        source("hq","Estimated from OSM way 23978061 and The Architecture of the United Arab Emirates pp. 55–57. No surveyed elevations."),
        source("proposal","East of HQ planner inputs and calculated metrics. Concept only.")])

    parts = list(massing(fixed_context[HQ][0]))
    roof = max(p["top"] for _,p in parts)
    for i,(g,p) in enumerate(parts):
        add("context",f"hq-part-{i}",feature(i,g,{})["geometry"],"hq_part","hq",
            part=p["part"],base_z_m=p["base"],height_m=p["top"]-p["base"],material_hint=p["color"])
    for way,(g,meta) in fixed_context.items():
        key,kind = f"osm-{way}",meta["kind"]
        if kind in ("road","walk","aisle"):
            for i,line in enumerate(getattr(g,"geoms",[g])):
                add("roads",f"{key}-{i}",feature(way,line,{})["geometry"],"road","osm",
                    width_m=None,fixed=True,surface_z_m=0,category=kind,name=meta["name"])
            continue
        geom = feature(way,g,{})["geometry"]
        if way == BLOCK_B:
            if version in ("1.4.0","1.5.0","1.6.0"):
                data["manifest.json"]["sources"].append(source("block-b",
                    "OSM relation 15081215 v2, outer 436235928 and inner 1126667290. "
                    "User confirms DM Block B matches HQ height. Estimated from HQ sections."))
                add("context",f"osm-relation-{way}",geom,"block_b","block-b",
                    height_m=roof,base_z_m=0,floors=None,material_hint="DM Block B | estimated HQ height")
                if version=="1.5.0" or detailed:
                    data["manifest.json"]["sources"].append(source("photos",
                        "Two user-supplied Block B views. Facade ratios, orientation and recesses interpreted."))
                    for i,(part,p) in enumerate(facade(g,roof)):
                        add("context",f"block-b-part-{i}",feature(i,part,{})["geometry"],
                            "block_b_part","photos",part=p["part"],base_z_m=p["base"],
                            height_m=p["top"]-p["base"],material_hint=p["color"])
            elif not legacy:
                add("context",f"osm-relation-{way}",geom,"block_b","osm",
                    height_m=None,base_z_m=0,floors=None,material_hint="DM Block B | footprint only")
                data["manifest.json"]["sources"][0]["description"] += (
                    ". Relation 15081215 v2, outer 436235928 and inner 1126667290. "
                    "DM Block B name supplied by user. Height unknown.")
        elif way == EAST:
            add("site",key,geom,"site","osm")
        elif way == HQ:
            add("context",key,geom,"headquarters","hq",height_m=roof,base_z_m=0,
                floors=7,material_hint="See estimated HQ parts")
        elif kind == "context":
            add("context",key,geom,"neighbor","osm",height_m=meta["height"] or None,
                base_z_m=0,floors=None,material_hint="context")
        else:
            add("context",key,geom,kind,"osm")

    for e,row in zip(plan.edits,result["features"],strict=True):
        geom = row["geometry"]
        if e.kind=="building":
            add("buildings",e.id,geom,"building",base_z_m=0,height_m=e.height,
                floors=e.floors,material_hint="terracotta",
                **(dict(parking_levels=e.parking_levels,spaces_per_floor=e.spaces_per_floor)
                   if version!="1.1.0" else {}))
            add("landuse","use-"+e.id,geom,"program",use=e.label or "Unspecified",
                environment="unclassified")
        elif e.kind=="green":
            add("landscape",e.id,geom,"planting",planting_type="Unspecified planting zone")
        elif e.kind=="canopy":
            depth=min(.25,e.height)
            add("landscape",e.id,geom,"solar_canopy",base_z_m=e.height-depth,
                height_m=depth,material_hint="PV")
        else:
            line=row["properties"]["centerline"]
            if e.kind=="path":
                add("connections",e.id,line,"path",surface_z_m=0,width_m=e.width)
            else:
                def end(index):
                    anchor = dict(position=line["coordinates"][index],deck_z_m=e.height,object_id=None)
                    if not legacy:
                        props = row["properties"]
                        targets = {BLOCK_B:f"osm-relation-{BLOCK_B}",HQ:f"osm-{HQ}"}
                        anchor["plan_target_id"] = (props["start_target"] if index==0
                                                    else targets.get(props["end_target"]))
                    return anchor
                add("connections",e.id,line,"bridge",width_m=e.width,variant="enclosed_glazed" if detailed else "study",
                    start=end(0),end=end(-1),attachment_status="unverified",material_hint="deck")

    if (version == "1.5.0" or detailed) and include_review:
        for review in result["bridge_reviews"]:
            result["warnings"].extend(f"Bridge {review['number']} | {key} — {value}"
                                      for key,value in review["checks"].items())
    data["parameters.json"]=dict(editor_plan=raw,warnings=result["warnings"],
        headquarters_reference_height_m=roof,verified_max_permitted_height_m=None,
        height_status="unverified",height_source_id=None,parking_strategy=f"{plan.levels} proposed basement levels",
        assumptions=["Mapped parking area only. HQ massing estimated. Road widths unknown.",
                     "Bridge endpoints are alignments without verified anchors."])
    methods=dict(area=("m²","Mapped lot polygon"),footprint=("m²","Sum of proposed footprints"),
        gfa=("m²","Footprint times floors"),far=("ratio","GFA divided by mapped area"),
        landscape=("%","Planting share of mapped area"),solar=("m²","PV plan area"),
        parking=("spaces","Surface plus basement proposal"))
    if version!="1.1.0":
        methods.update(podium_area=("m²","Footprint times above-ground parking levels"),
                       program_area=("m²","Gross area less above-ground parking"),
                       parking=("spaces","Surface plus basement and building parking inputs"))
    data["metrics.json"]=dict(status="calculated",results=[
        dict(name=k,value=value,unit=methods[k][0],method=methods[k][1],
             source_id="osm" if k=="area" else "proposal",assumed=k!="area")
        for k,value in result["metrics"].items() if value is not None])
    data["climate.json"]=dict(status="not_calculated",weather_source_id=None,
        results=[],limitations=["No weather analysis performed."])
    origin = fixed_context[EAST][0].centroid
    data["visualization.json"]=dict(origin=reverse.transform(origin.x,origin.y),axes="east_north_up",
        label="Conceptual AI-generated visualization — not a surveyed or approved proposal")
    if detailed:
        model=result["campus"]
        data["manifest.json"]["sources"].append(source("tmyx",sun.SOURCE+" SHA256 "+sun.HASH))
        data["climate.json"]=sun.climate(model["climate"])
        data["visualization.json"]["parts"]=model["parts"]
        data["visualization.json"]["sun"]=model["climate"]["sun"]
        data["parameters.json"]["assumptions"].append(
            "Proposed portals, terrace planting and parking symbols. No wall cut, ramp grade or street access verified.")
    data["manifest.json"]["content_sha256"]=digest(data)
    return data


def freeze(option):
    # Normalize edits made directly in Python just like incoming HTTP JSON
    # (e.g. 17 and 17.0 must serialize identically for round-trip checks).
    option=type(option).model_validate(option.model_dump())
    data=documents(option,datetime.now(timezone.utc).isoformat())
    stream=io.BytesIO()
    with ZipFile(stream,"w",compression=ZIP_DEFLATED) as z:
        for name,doc in data.items():
            z.writestr(name,json.dumps(doc,ensure_ascii=False,allow_nan=False))
    read_package(stream)
    return stream.getvalue()


def restore(payload):
    from main import Option
    data=read_package(io.BytesIO(payload))
    manifest=data["manifest.json"]
    if manifest["schema_version"] not in ("1.1.0","1.2.0","1.3.0","1.4.0","1.5.0","1.6.0"):
        raise ValueError("Select an east-lot planner ZIP.")
    option=Option(name=manifest["name"],plan=data["parameters.json"]["editor_plan"])
    rebuilt=documents(option,manifest["exported_at"],manifest["schema_version"])
    # Pre-P0 1.5 exports have the same schema but fewer generated warnings.
    if manifest["schema_version"]=="1.5.0" and rebuilt["manifest.json"]["content_sha256"]!=manifest["content_sha256"]:
        rebuilt=documents(option,manifest["exported_at"],"1.5.0",include_review=False)
    if rebuilt["manifest.json"]["content_sha256"]!=manifest["content_sha256"]:
        raise ValueError("The package differs from the planner geometry or current source snapshot.")
    return option


def register(app, Option):
    @router.post("/api/export")
    def export(option: Option):
        try:
            return Response(freeze(option),media_type="application/zip",
                            headers={"Content-Disposition":'attachment; filename="deira.zip"'})
        except (ValueError,ValidationError) as exc:
            raise HTTPException(422,"Package validation failed. "+str(exc).splitlines()[0][:180]) from exc

    @router.post("/api/import")
    async def load(request: Request):
        payload=bytearray()
        async for chunk in request.stream():
            if len(payload)+len(chunk)>8*1024**2:
                raise HTTPException(413,"ZIP exceeds 8 MB.")
            payload.extend(chunk)
        try:
            return restore(payload)
        except (BadZipFile,ValueError,ValidationError,RuntimeError,KeyError,TypeError) as exc:
            raise HTTPException(422,"Cannot restore this ZIP. "+str(exc).splitlines()[0][:180]) from exc
    app.include_router(router)
