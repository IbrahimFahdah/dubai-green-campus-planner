"""Check camera corridors against source and detail volumes in local metres."""
import json,sys
from pathlib import Path
from shapely.geometry import Point,Polygon,LineString
from shapely import STRtree
import math

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from reader import load
folder=root/"output/p7"
track=json.loads((folder/"track.json").read_text())
stage=json.loads((root/"output/p6/stage.json").read_text())
data,shapes=load(root/"output/p5/Garden-Court.zip")
assert data["manifest.json"]["content_sha256"]==stage["digest"]
items=[]
for row in data["context.geojson"]["features"]:
    props=row["properties"]
    if props["kind"] in ("block_b","headquarters","neighbor") and props["height_m"]:
        items.append((row["id"],shapes[row["id"]],0,props["height_m"]))
for p in data["visualization.json"]["parts"]:
    items.append((p["kind"],Polygon(p["ring"]),p["low"],p["high"]))
index=STRtree([i[1] for i in items])
collisions=[]
speeds={}
for start,stop,name in track["cuts"]:
    peak=0
    for f in range(start,stop+1):
        x,y,z=track["eyes"][f-1]
        if f!=start:peak=max(peak,24*math.dist((x,y,z),track["eyes"][f-2]))
        point=Point(x,y)
        for i in index.query(point,predicate="dwithin",distance=.17):
            kind,poly,low,high=items[i]
            if low-.17<=z<=high+.17:collisions.append([f,kind])
        if name=="Bridge walk":
            assert shapes["link"].distance(point)<1.75 and 9.6<z<9.7
            d=(f-1)*1.02/27
            assert point.distance(Point(-36.6+d*math.sin(math.radians(-114)),52.5-d*math.cos(math.radians(-114))))>.75
        if name=="19b Street" and z<2.1:
            for vehicle in stage["traffic"]:
                assert point.distance(Point(vehicle[f-1][:2]))>2.6
    speeds[name]=round(peak,2)
report=dict(frames=len(track["eyes"]),peak_speed_m_s=speeds,source_conflicts=collisions)
print(str(report)[:700])
(folder/"camera-check.json").write_text(json.dumps(report,indent=2))
assert len(track["eyes"])==720 and not collisions
