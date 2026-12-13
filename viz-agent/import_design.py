"""Preflight a real planner ZIP, build a Blender scene and verify the saved geometry."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import random
from math import hypot
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from reader import load
from contract import features, require, TOLERANCE_M
from shapely.geometry.polygon import orient
from shapely.geometry import Point


def parking_rows(ring):
    """Illustrative perimeter stalls. Fit them inside each wall, skipping corners."""
    from shapely.geometry import Polygon
    poly=Polygon(ring)
    occupied=[]
    rows=[]
    for a,b in zip(ring,ring[1:]+ring[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=hypot(dx,dy)
        if length<4:
            continue
        u,v=dx/length,dy/length
        count=int((length-1)/3)
        for i in range(count):
            along=length/2+(i-(count-1)/2)*3
            x,y=a[0]+u*along-v*3.9,a[1]+v*along+u*3.9
            bay=Polygon([(x+s*u-t*v,y+s*v+t*u) for s,t in
                         [(-1.49,-3),(1.49,-3),(1.49,3),(-1.49,3)]])
            if poly.contains(bay) and not any(g.intersects(bay) for g in occupied):
                occupied.append(bay)
                rows.append((x,y,u,v))
    return rows


def planting(job):
    from shapely.geometry import Polygon
    from shapely import prepare as index
    rng=random.Random(47)
    sites=[]
    crowns=[]
    for row in job["objects"]:
        if row["kind"]!="planting":
            continue
        poly=Polygon(row["ring"])
        west,south,east,north=poly.bounds
        inner=poly.buffer(-1.25)
        index(poly)
        for _ in range(int(poly.area*1.6)):
            x,y=rng.uniform(west,east),rng.uniform(south,north)
            p=Point(x,y)
            if not poly.contains(p):
                continue
            if inner.contains(p) and all((x-a)**2+(y-b)**2>50 for a,b in crowns):
                crowns.append((x,y))
                sites.append(("palm" if rng.random()<.53 else "tree",x,y,rng.uniform(.79,1.21)))
            else:
                sites.append(("tuft" if rng.random()<.73 else "aloe",x,y,rng.uniform(.5,1.24)))
    return sites


def prepare(path):
    data, shapes = load(path)
    manifest = data["manifest.json"]
    require(manifest["schema_version"] in ("1.1.0","1.2.0","1.3.0","1.4.0","1.5.0","1.6.0"),"Use a Deira planner export")
    detailed=manifest["schema_version"]=="1.6.0"
    jobs=[]
    for f in features(data):
        p=f["properties"]
        k=p["kind"]
        key=f["id"]
        g=shapes[key]
        row=dict(id=key,kind=k,meta=p)
        low=high=0
        if k in ("headquarters","program") or (k=="block_b" and manifest["schema_version"] in ("1.5.0","1.6.0")):
            row["reference"]=True
        if detailed and k in ("building","bridge","path","planting","solar_canopy"):
            row["reference"]=True
        if k in ("path","bridge"):
            row["alignment"]=list(g.coords)
            g=g.buffer(p["width_m"]/2,cap_style="flat")
        if k=="bridge":
            high=p["start"]["deck_z_m"]
            require(high==p["end"]["deck_z_m"], "Only level study decks supported")
            low=max(0,high-.25)
        elif k in ("building","hq_part","solar_canopy","neighbor","block_b","block_b_part"):
            low=p["base_z_m"]
            high=low+(p["height_m"] or 0)
        elif k=="site":
            low=-.12
        if k=="block_b" or (k=="block_b_part" and g.interiors):
            from shapely import constrained_delaunay_triangles
            # Orient the outer wall and the opening in opposite directions.
            g = orient(g)
            row["outer_count"] = len(g.exterior.coords)-1
            vertices = list(g.exterior.coords)[:-1] + list(g.interiors[0].coords)[:-1]
            row["ring"] = vertices
            row["faces"] = [[vertices.index(v) for v in list(orient(t).exterior.coords)[:-1]]
                            for t in constrained_delaunay_triangles(g).geoms]
            row["area"] = g.area
        elif k=="road":
            row["line"]=list(g.coords)
        else:
            require(g.geom_type=="Polygon" and not g.interiors,
                    f"{key}: complex or holed footprint requires review")
            row["ring"]=list(orient(g,sign=1).exterior.coords)[:-1]
            row["area"]=g.area
            if k=="building" and p.get("parking_levels"):
                row["bays"]=parking_rows(row["ring"])
        row.update(low=low,high=high)
        jobs.append(row)
    for i,part in enumerate(data["visualization.json"].get("parts",[])):
        jobs.append(dict(id=f"detail-{i}",kind="detail",meta={k:v for k,v in part.items() if k!="ring"},
                         ring=part["ring"],low=part["low"],high=part["high"]))
    return dict(manifest=manifest,visualization=data["visualization.json"],climate=data["climate.json"],
                warnings=data["parameters.json"]["warnings"],objects=jobs)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("package",type=Path)
    parser.add_argument("--blender",default=shutil.which("blender") or
                        r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--stills",action="store_true",help="Garden Court architectural views")
    parser.add_argument("--draft",action="store_true",help="Lower resolution stills for review")
    args=parser.parse_args()
    job=prepare(args.package)
    out=(args.output or args.package.parent).resolve()
    out.mkdir(parents=True,exist_ok=True)
    name=args.package.stem + ("-Studio" if args.stills else "")
    job["stills"]=args.stills
    if args.stills:
        job["plants"]=planting(job)
    job["draft"]=args.draft
    job["preview"]=args.preview
    with TemporaryDirectory(dir=out) as tmp:
        work=Path(tmp)
        (work/"job.json").write_text(json.dumps(job,allow_nan=False),encoding="utf8")
        env=os.environ.copy()
        env.pop("PYTHONPATH",None)
        with (out/(name+".log")).open("w") as log:
            subprocess.run([args.blender,"-b","--factory-startup","--python-exit-code","1",
                "--python",str(Path(__file__).with_name("import_scene.py")),"--",str(work)],
                check=True,stdout=log,stderr=subprocess.STDOUT,env=env)
        report=json.loads((work/"report.json").read_text())
        require(report["max_error_m"]<=TOLERANCE_M,"Blender coordinate mismatch")
        require(report["count"]==len(job["objects"]),"Missing Blender geometry")
        outputs=[".blend",".json"]
        if args.preview:
            outputs.append(".png")
        if args.stills:
            outputs.extend(["-Aerial.png","-Courtyard.png"])
        for ext in outputs:
            src=work/("report.json" if ext==".json" else "design"+ext)
            src.replace(out/(name+ext))
        print(out/(name+".blend"),report)


if __name__=="__main__":
    main()
