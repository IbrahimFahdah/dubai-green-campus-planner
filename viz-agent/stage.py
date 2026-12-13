"""Register P6 presentation anchors and validate on the frozen Garden Court design."""
import hashlib
import json
import math
from pathlib import Path
import random
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from reader import load
from shapely.geometry import Point,Polygon,box
from shapely.affinity import translate,rotate
from shapely.ops import unary_union
from shapely import prepare

folder=ROOT/"output/p6"
folder.mkdir(exist_ok=True)
data,shapes=load(ROOT/"output/p5/Garden-Court.zip")
digest=data["manifest.json"]["content_sha256"]
if digest!="7070094d3912cd8700cff9e2c7f94ca246bcea8b74a7d6a20ad1a936d3fc2514":
    raise ValueError("Review changed Garden Court layout before staging")
parts=data["visualization.json"]["parts"]
def pick(kind):
    return [Polygon(p["ring"]) for p in parts if p["kind"]==kind]
def world(x,y):
    a=math.radians(-23)
    return x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)

actors=[]
def person(i,x,y,z,angle,kind):
    actors.append(dict(index=i,position=[x,y,z],yaw=angle,kind=kind))

for i,x,y,angle in [(0,-.7,6,0),(1,-7.5,-7.5,70),(2,1,12,180),(3,27,-8,-90)]:
    a,b=world(x,y)
    assert any(g.covers(Point(a,b).buffer(.46)) for g in pick("paving"))
    person(i,a,b,.025,math.radians(angle-23),"paving")
line=shapes["link"]
a,b=line.interpolate(9).coords[0]
x,y=line.interpolate(10).coords[0]
person(4,a-.7*(y-b),b+.7*(x-a),8,math.atan2(x-a,b-y),"deck")
seat=next(Polygon(p["ring"]) for p in parts if p["kind"]=="bench" and p["high"]==.49 and p["owner"]=="oasis")
person(5,seat.centroid.x,seat.centroid.y+.17,.01,math.pi,"bench")

parked=[]
bays=pick("bay")
for p in parts:
    if p["kind"]!="car" or p["low"]!=.2:continue
    center=Polygon(p["ring"]).centroid
    a,b=p["ring"][1:3]
    angle=math.atan2(b[0]-a[0],a[1]-b[1])
    if len(parked)%3==1:angle+=math.pi
    # Envelope covers all four presentation cars, including mirrors.
    footprint=translate(rotate(box(-1.06,-2.4,1.06,2.4),angle,use_radians=True),center.x,center.y)
    assert any(bay.covers(footprint) for bay in bays)
    parked.append(dict(position=[center.x,center.y,.036],yaw=angle,index=len(parked)%4))

road=shapes["osm-139639889-0"]
traffic=[]
blockers=unary_union([shapes[k] for k in ["osm-680619106","osm-relation-15081215","osm-23978061"]])
for i,start in enumerate([6,22,39]):
    poses=[]
    for frame in range(193):
        distance=start+frame/24*4.8
        p=road.interpolate(distance)
        a,b=[road.interpolate(distance+s) for s in (-2.3,2.3)]
        angle=math.atan2(b.x-a.x,a.y-b.y)
        g=translate(rotate(box(-1.06,-2.4,1.06,2.4),angle,use_radians=True),p.x,p.y)
        assert g.disjoint(blockers)
        poses.append([p.x,p.y,angle])
    traffic.append(poses)
assert min(math.dist(a[:2],b[:2]) for r,s in zip(traffic,traffic[1:]) for a,b in zip(r,s))>14
# The gray strip is a presentation surface, never a measured carriageway.
asphalt=road.buffer(1.65,cap_style="flat",join_style="round")
assert asphalt.disjoint(blockers)
rng=random.Random(721)
planting=[]
for g in pick("garden"):
    west,south,east,north=g.bounds
    inside=g.buffer(-.36).difference(seat.buffer(1.1))
    prepare(inside)
    for _ in range(int(g.area*2.3)):
        p=Point(rng.uniform(west,east),rng.uniform(south,north))
        if inside.contains(p): planting.append([p.x,p.y,rng.uniform(.45,1.08)])
layout=dict(digest=digest,people=actors,parked=parked,traffic=traffic,planting=planting,
            asphalt=list(asphalt.exterior.coords)[:-1])
(folder/"stage.json").write_text(json.dumps(layout))
assets=ROOT/"viz-agent/assets/p6"
catalog=json.loads((assets/"catalog.json").read_text("utf-8-sig"))
sources={m["slug"]:m["url"] for m in catalog}
register={}
for f in assets.glob("*.glb"):
    register[f.stem]=dict(source=sources.get(f.stem,"https://www.innerscene.com/tools/library/3d-parts/"+f.stem),
                          license="CC0",sha256=hashlib.sha256(f.read_bytes()).hexdigest())
if register!=json.loads((assets/"sources.json").read_text()):
    raise ValueError("Review changed P6 models before updating the asset register")
# Browser anchors are presentation only. Suppress them on changed geometry.
anchors=[p for p in parts if p["kind"] in ("paving","deck","bench","floor")]
browser=dict(anchors=anchors,asphalt=layout["asphalt"])
(ROOT/"planner-ui/cast.json").write_text(json.dumps(browser))
print(len(actors),"people",len(parked),"parked",len(planting),"understory positions")
