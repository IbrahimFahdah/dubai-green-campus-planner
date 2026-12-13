"""Runs only in Blender. Build editable objects from validated local metres."""
import bpy
import json
import math
from pathlib import Path
import sys
from mathutils import Vector

folder=Path(sys.argv[-1])
job=json.loads((folder/"job.json").read_text("utf8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system="METRIC"
scene.unit_settings.scale_length=1
scene["manifest"]=json.dumps(job["manifest"])
scene["warnings"]=json.dumps(job["warnings"])
scene["climate"]=json.dumps(job["climate"])
scene["label"]=job["visualization"]["label"]
scene["origin"]=job["visualization"]["origin"]
palette=dict(site="#e3d7bd",building="#c87d5b",planting="#71a667",solar_canopy="#34558b",
             bridge="#9b548c",path="#efb84f",block_b="#39857d",neighbor="#c2caca",road="#59696a",park="#9abc87",
             parking="#d2cabf",headquarters="#136455",program="#928980")
groups={}
materials={}


def color(code):
    if code not in materials:
        mat=bpy.data.materials.new(code)
        rgba=[(int(code[i:i+2],16)/255)**2.2 for i in (1,3,5)]+[1]
        mat.diffuse_color=rgba
        mat.use_nodes=True
        mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=rgba
        materials[code]=mat
    return materials[code]


def group(name):
    if name not in groups:
        groups[name]=bpy.data.collections.new(name)
        scene.collection.children.link(groups[name])
    return groups[name]


def geometry(row):
    low,high=row["low"],row["high"]
    ring=row.get("ring",row.get("line"))
    n=len(ring)
    xyz=[(x,y,low) for x,y in ring]
    faces,edges=[],[]
    if "line" in row:
        edges=[(i,i+1) for i in range(n-1)]
    elif "faces" in row:
        faces=row["faces"]
        if high > low:
            xyz.extend((x,y,high) for x,y in ring)
            faces = [f[::-1] for f in row["faces"]]
            faces.extend([v+n for v in f] for f in row["faces"])
            split = row["outer_count"]
            for first,stop in ((0,split),(split,n)):
                for i in range(first,stop):
                    j = i+1 if i+1<stop else first
                    faces.append([i,j,j+n,i+n])
    elif low==high:
        faces=[list(range(n))]
    else:
        xyz.extend((x,y,high) for x,y in ring)
        faces=[list(reversed(range(n))),list(range(n,2*n))]
        for i in range(n):
            j=(i+1)%n
            faces.append([i,j,j+n,i+n])
    return xyz,edges,faces


def stroke(key,points,z,radius,mat):
    curve=bpy.data.curves.new(key,"CURVE")
    curve.dimensions="3D"
    curve.bevel_depth=radius
    curve.bevel_resolution=0
    spline=curve.splines.new("POLY")
    spline.points.add(len(points)-1)
    for pt,(x,y) in zip(spline.points,points):
        pt.co=(x,y,z,1)
    curve.materials.append(mat)
    obj=bpy.data.objects.new(key,curve)
    group("Road symbols | display only").objects.link(obj)


for row in job["objects"]:
    key,k,p=row["id"],row["kind"],row["meta"]
    mesh=bpy.data.meshes.new(key)
    mesh.from_pydata(*geometry(row))
    mesh.update()
    obj=bpy.data.objects.new(key,mesh)
    group(p["layer"] if k=="detail" else k).objects.link(obj)
    obj["feature_id"]=key
    obj["properties"]=json.dumps(p)
    if "alignment" in row:
        obj["local_alignment"]=json.dumps(row["alignment"])
    mat=color(p["color"] if k=="detail" else p["material_hint"] if k in ("hq_part","block_b_part") else palette[k])
    if k=="detail" and p["kind"]=="glass":
        shader=mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Transmission Weight"].default_value=.85
        shader.inputs["Roughness"].default_value=.12
    mesh.materials.append(mat)
    if row.get("reference"):
        obj.hide_render=True
        obj.hide_set(True)
    if k=="road":
        stroke("symbol-"+key,row["line"],0,.32 if p["category"]=="road" else .12,mat)
    if k=="site":
        # Keep the exact top surface for inspection, avoid coplanar planting flicker.
        obj.hide_render=True
        obj.hide_set(True)
        stroke("site boundary",row["ring"]+[row["ring"][0]],0,.23,color("#12634e"))

# Presentation geometry is separate from source objects.
bpy.ops.mesh.primitive_plane_add(size=3000,location=(0,0,-.035))
bpy.context.object.name="Display ground"
bpy.context.object.data.materials.append(color("#ebe6d8"))
bpy.ops.object.camera_add(location=(-90,245,385))
cam=scene.camera=bpy.context.object
cam.data.type="ORTHO"
cam.data.ortho_scale=343
cam.data.clip_end=2500
cam.rotation_euler=(Vector((-52,0,4))-cam.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.light_add(type="SUN",rotation=(.35,-.5,-.25))
bpy.context.object.data.energy=2.5
bpy.context.object.data.angle=.12
scene.world=bpy.data.worlds.new("Sky")
scene.world.color=(.7,.79,.93)
scene.render.engine="CYCLES"
if "sun" in job["visualization"]:
    sun=Vector(job["visualization"]["sun"])
    bpy.context.object.rotation_euler=sun.to_track_quat("Z","Y").to_euler()
    bpy.context.object.data.energy=3 if sun.z>0 else 0
scene.cycles.device="CPU"
scene.cycles.samples=6
scene.cycles.max_bounces=2
scene.cycles.use_denoising=True
scene.render.resolution_x=1280
scene.render.resolution_y=800
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.use_stamp=True
for key in dir(scene.render):
    if key.startswith("use_stamp_") and key not in ("use_stamp_note",):
        setattr(scene.render,key,False)
scene.render.use_stamp_note=True
scene.render.stamp_note_text=scene["label"]
scene.render.stamp_font_size=16
scene.render.stamp_background=(.02,.09,.1,1)
scene.render.stamp_foreground=(1,1,1,1)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.region_3d.view_perspective="CAMERA"
            space.shading.color_type="MATERIAL"
            space.overlay.show_overlays=False
bpy.ops.object.select_all(action="DESELECT")
scene.render.filepath="//preview.png"
sys.path.insert(0,str(Path(__file__).resolve().parent))
if "parts" not in job["visualization"] and any("bays" in row for row in job["objects"]):
    import parking
    parking.build(job,scene,group,not job.get("stills"))
if job.get("stills"):
    import studio
    studio.build(job,scene,group)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"design.blend"))
bpy.ops.wm.open_mainfile(filepath=str(folder/"design.blend"))
if json.loads(bpy.context.scene["warnings"]) != job["warnings"]:
    raise ValueError("Planner warnings changed on reopening")
if json.loads(bpy.context.scene["climate"]) != job["climate"]:
    raise ValueError("Climate changed on reopening")
objs={o["feature_id"]:o for o in bpy.context.scene.objects if "feature_id" in o}
maximum=0
area_error=0
for row in job["objects"]:
    obj=objs[row["id"]]
    xyz,edges,faces=geometry(row)
    for actual,expected in zip(obj.data.vertices,xyz,strict=True):
        maximum=max(maximum,math.dist(obj.matrix_world@actual.co,expected))
    if "area" in row:
        area = obj.data.polygons[0].area
        if "faces" in row:
            area = sum(obj.data.polygons[i].area for i in range(len(row["faces"])))
            if row["high"] > row["low"] and not math.isclose(
                    max(v.co.z for v in obj.data.vertices),row["high"],abs_tol=.001):
                raise ValueError("Block B roof elevation changed")
        delta=abs(area-row["area"])
        area_error=max(area_error,delta)
        if delta>max(.01,row["area"]*.0001):
            raise ValueError("Footprint area changed: "+row["id"])
    if "alignment" in row and json.loads(obj["local_alignment"])!=row["alignment"]:
        raise ValueError("Alignment changed: "+row["id"])
    if json.loads(obj["properties"])!=row["meta"]:
        raise ValueError("Feature metadata changed: "+row["id"])
report=dict(count=len(objs),max_error_m=maximum,max_area_error_m2=area_error,
            scenario=job["manifest"]["scenario_id"],warnings=job["warnings"])
if job.get("stills"):
    report["stills"]=studio.render(folder,bpy.context.scene)
(folder/"report.json").write_text(json.dumps(report,indent=2))
if job["preview"]:
    bpy.context.scene.render.filepath=str(folder/"design.png")
    bpy.ops.render.render(write_still=True)
