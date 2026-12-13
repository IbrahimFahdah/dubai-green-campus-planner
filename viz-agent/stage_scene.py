"""Build a standalone packed P6 presentation from the exact P5 scene in background mode."""
import bpy, sys, json, hashlib, random, math, array
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from studio import mat,tree,palm,tuft,instance,world,V,Z,asset,Batch
from entourage import load,place,cars,people,assets

out=here.parent/"output/p6"
layout=json.loads((out/"stage.json").read_text())
scene=bpy.context.scene
if json.loads(scene["manifest"])["content_sha256"]!=layout["digest"]:
    raise ValueError("Wrong P5 input")
def snapshot(s):
    result={}
    for o in s.objects:
        if "feature_id" not in o:continue
        coords=array.array("f",[0])*(3*len(o.data.vertices))
        o.data.vertices.foreach_get("co",coords)
        digest=hashlib.sha256(coords.tobytes())
        digest.update(json.dumps([list(row) for row in o.matrix_world]+[o["properties"],o.get("local_alignment")]).encode())
        result[o["feature_id"]]=digest.hexdigest()
    return result
before=snapshot(scene)
assert len(before)==2706
def group(name):
    c=bpy.data.collections.new("P6 | "+name)
    scene.collection.children.link(c)
    return c
walkers=group("People | posed")
garage=group("Parked")
moving=group("19b | illustrative traffic")
garden=group("Planting")
views=group("Review cameras")
street=group("Surface symbols")
for name,info in json.loads((assets/"sources.json").read_text()).items():
    assert hashlib.sha256((assets/(name+".glb")).read_bytes()).hexdigest()==info["sha256"]
fleet=[load(name) for name in cars]
cast=[load(name) for name in people]
for p in layout["people"]:
    i=p["index"]
    root=place(cast[i],walkers,list(people)[i],p["position"],p["yaw"])
    root["pose"]="Static presentation pose"
for j,p in enumerate(layout["parked"]):
    place(fleet[p["index"]],garage,"Bay car %02d"%j,p["position"],p["yaw"])
scene.render.fps=24
scene.frame_start=1
scene.frame_end=193
for i,path in enumerate(layout["traffic"]):
    car=place(fleet[i],moving,"Traffic %d"%i,(0,0,0))
    car["note"]="Illustrative 4.8 m/s along mapped centerline. Static wheel meshes."
    for f,(x,y,a) in enumerate(path,1):
        car.location=(x,y,.008)
        car.rotation_euler.z=a
        car.keyframe_insert(data_path="location",frame=f)
        car.keyframe_insert(data_path="rotation_euler",frame=f)
scene.frame_set(73)
# Preserve all authored solids and only hide presentation proxies.
rng=random.Random(527)
mats={"bark":mat("Bark","825837",size=13,bump=.06),"olive":mat("Stem","9c984e")}
for name,colors in dict(palm=["476726","779633","596f28","849447"],
    grass=["829451","bcc37d","bd9d58","738641"],leaf=["406432","80a945","81a049","618342"]).items():
    for i,c in enumerate(colors):mats[name+str(i)]=mat(name+str(i),c)
trees=[tree(mats),palm(mats),tree(mats)]
tufts=[tuft(mats),tuft(mats,True)]
for x,y,s in layout["planting"]:
    instance(tufts[int(rng.random()<.24)],garden,(x,y,.01),s,rng.random()*6.28)
stone=mat("Honed sandstone","ebd9c0",texture="stone.jpg",size=5,bump=.01)
tiles=mat("Paved walk","e3cfac",texture="tiles.jpg",size=4,bump=.017)
sand=mat("Site sand","d9cab0",size=3,bump=.025)
window=mat("Insulated glass","407178",.14,.62)
wood=mat("Satin oak","aa7855",size=9,bump=.004)
paint=mat("Satin metal","c79356",.25,.58)
lawn=mat("Garden bed","738c42",size=5,bump=.025)
panels=mat("Solar laminate","17385a",.17,.54)
asphalt=mat("Illustrative traffic strip","52585b",size=38,bump=.008)
ground=bpy.data.objects["Display ground"]
ground.data.materials[0]=sand
mesh=bpy.data.meshes.new("Schematic 19b traffic surface")
ring=layout["asphalt"]
mesh.from_pydata([(x,y,.008) for x,y in ring],[],[tuple(reversed(range(len(ring))))])
mesh.materials.append(asphalt)
instance(mesh,street)
for o in bpy.data.collections["Road symbols | display only"].objects:
    if "139639889" in o.name or o.name=="site boundary":o.hide_render=True;o.hide_set(True)
n=0
soffit=Batch()
bronze=mat("Bronze battens","82573a",.45,.22)
trim=mat("Canopy trim","313d40",.35,.62)
lum=mat("Linear diffuser","ffecd5")
shader=lum.node_tree.nodes.get("Principled BSDF")
shader.inputs["Emission Color"].default_value=(1,.82,.57,1)
shader.inputs["Emission Strength"].default_value=3
for o in list(scene.objects):
    if "feature_id" not in o:continue
    p=json.loads(o["properties"])
    k=p["kind"]
    if k=="shade":
        pts=[v.co.copy() for v in o.data.vertices[:4]]
        a,b=max(zip(pts,pts[1:]+pts[:1]),key=lambda pair:(pair[1]-pair[0]).length)
        u=(b-a).normalized()
        v=Z.cross(u)
        length=(b-a).length
        w=max((pt-a).dot(v) for pt in pts)
        mid=(a+b)*.5+v*w*.5
        for j in range(1,int(w/.15)):
            soffit.block(a+u*length*.5+v*j*.15-Z*.04,u*length,v*.084,Z*.08,bronze)
        for side in (-1,1):
            soffit.block(mid+v*side*(w/2-.05)+Z*.045,u*length,v*.12,Z*.3,trim)
            soffit.block(mid+v*side*w*.31-Z*.101,u*length,v*.045,Z*.034,lum)
        for j in range(1,math.ceil(length/3)):
            soffit.block(a+u*j*3+v*w*.5-Z*.14,u*.07,v*w,Z*.12,trim)
    if k in ("trunk","crown","car","wheel"):
        o.hide_render=True
        o.hide_set(True)
    if k=="trunk":
        c=sum((v.co for v in o.data.vertices),V())/len(o.data.vertices)
        mesh=trees[n%3]
        height=max(v.co.z for v in mesh.vertices)
        instance(mesh,garden,(c.x,c.y,.01),5.44/height,rng.random()*6.28)
        n+=1
    if k=="site":
        base=o.copy();base.data=o.data.copy();del base["feature_id"]
        base.name="Paved plaza";street.objects.link(base)
        base.data.materials[0]=tiles;base.location.z=-.012
        base.hide_render=False;base.hide_set(False)
    if k=="glass":
        bs=o.data.materials[0].node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value=(.87,.97,1,1)
        bs.inputs["Transmission Weight"].default_value=1
        bs.inputs["Roughness"].default_value=.019
    if k=="light":
        bs=o.data.materials[0].node_tree.nodes.get("Principled BSDF")
        bs.inputs["Emission Color"].default_value=(1,.86,.61,1)
        bs.inputs["Emission Strength"].default_value=4
    finish={"paving":tiles,"window":window,"garden":lawn,"spandrel":stone,"deck":wood,
            "shade fin":paint,"bench":wood,"module":panels,"rib":stone,"parapet":stone}.get(k)
    if k=="block_b_part" and p["part"]=="stone frame":finish=stone
    if finish:o.data.materials[0]=finish
assert n==101
instance(soffit.mesh("PV canopy | soffit battens and lights"),street)
for j in range(6):
    light=bpy.data.lights.new("Podium wash","AREA")
    light.energy=115
    light.shape="RECTANGLE"
    light.size=3
    light.size_y=.35
    lamp=bpy.data.objects.new(light.name,light)
    street.objects.link(lamp)
    lamp.location=world(11+j*9,40.5,3.62)
scene.world.use_nodes=True
net=scene.world.node_tree
sky=net.nodes.new("ShaderNodeTexEnvironment")
sky.image=bpy.data.images.load(str(asset/"afternoon.hdr"))
bg=net.nodes.get("Background")
net.links.new(sky.outputs[0],bg.inputs["Color"])
bg.inputs["Strength"].default_value=.72
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=.48
scene.render.stamp_note_text="Garden Court   /   Concept study   •   Illustrative people, traffic and street surfaces   •   Unsurveyed"
scene.render.stamp_font_size=16
scene.render.resolution_x=1600
scene.render.resolution_y=1000
scene.cycles.samples=22
scene.cycles.max_bounces=6
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.04
scene.cycles.sample_clamp_indirect=4
scene["presentation"]="Static posed people. Traffic blocking at 24 fps. P5 geometry and clearance caveats retained."
scene["CC0 sources"]=(assets/"sources.json").read_text()
for name,eye,target,lens in [
    ("Courtyard",world(-1,-6,1.65),world(-4,19,2.8),23),
    ("Crossing",V((-53,35,5.5)),V((-42,56,7)),25),
    ("Promenade",world(-19,-8.2,1.68),world(3,-7,2),25),
    ("Campus",world(-115,135,148),world(-12,5,1),34),
    ("Parking",world(7,40.4,1.48),world(34,41,1.32),24),
    ("Seating",V((-36.7,-25.1,1.48)),V((-36.55,-29.35,.94)),38)]:
    data=bpy.data.cameras.new(name)
    data.lens=lens
    camera=bpy.data.objects.new("P6 "+name,data)
    views.objects.link(camera)
    camera.location=eye
    camera.rotation_euler=(target-eye).to_track_quat("-Z","Y").to_euler()
    if name=="Courtyard":scene.camera=camera
bpy.ops.file.pack_all()
path=out/"Garden-Court-P6.blend"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(path))
s=bpy.context.scene
assert before==snapshot(s)
images=[im for im in bpy.data.images if im.source=="FILE"]
assert all(im.packed_file for im in images) and len(images)==51
err=0
for frame in range(1,194):
    s.frame_set(frame)
    for i,track in enumerate(layout["traffic"]):
        x,y,a=track[frame-1]
        obj=bpy.data.objects["Traffic %d"%i]
        err=max(err,math.dist(obj.location,(x,y,.008)),abs(obj.rotation_euler.z-a))
assert err<.001
report=dict(source=layout["digest"],preserved=len(before),packed=len(images),people=len(layout["people"]),
            parked=len(layout["parked"]),moving=3,checked_frames=193,traffic_max_component_error=err,
            trees=n,groundcover=len(layout["planting"]),size=path.stat().st_size)
(out/"verified.json").write_text(json.dumps(report,indent=2))
print(report)
