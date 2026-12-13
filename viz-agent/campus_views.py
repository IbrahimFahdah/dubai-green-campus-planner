"""Review cameras derived from the exported bridge. No edits to the source scene."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

scene=bpy.context.scene
folder=Path(bpy.data.filepath).parent
obj=next(o for o in scene.objects if o.get("feature_id")=="link")
line=json.loads(obj["local_alignment"])
z=json.loads(obj["properties"])["start"]["deck_z_m"]
a,b=[Vector((*xy,z+1.65)) for xy in (line[0],line[-1])]
u=(b-a).normalized()
mid=(a+b)*.5
v=Vector((-u.y,u.x,0))
cam=scene.camera
cam.data.type="PERSP"
scene.cycles.max_bounces=8
scene.cycles.samples=20
scene.cycles.use_denoising=True
scene.view_settings.exposure=.7
scene.world.color=(.7,.81,.93)
scene.world.use_nodes=True
background=scene.world.node_tree.nodes.get("Background")
background.inputs["Color"].default_value=(.64,.81,1,1)
background.inputs["Strength"].default_value=.84
scene.render.resolution_x=1440
scene.render.resolution_y=900
scene.render.stamp_font_size=16
scene.render.stamp_note_text="Proposed glazed link | Illustrative portals and landings | Access and clearances unverified"
for mat in bpy.data.materials:
    if mat.name=="#79b3c0":
        node=mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Transmission Weight"].default_value=1
        node.inputs["Base Color"].default_value=(.88,.977,1,1)
        node.inputs["Roughness"].default_value=.018
    if mat.name=="#fff2bb":
        node=mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Emission Color"].default_value=(1,.86,.6,1)
        node.inputs["Emission Strength"].default_value=5
prefs=bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX","CUDA"):
    try:
        prefs.compute_device_type=backend
        prefs.refresh_devices()
        if any(d.type==backend for d in prefs.devices):
            for d in prefs.devices: d.use=d.type==backend
            scene.cycles.device="GPU"
            break
    except (RuntimeError,TypeError):
        continue
for name,eye,target,lens in [
    ("Exterior",mid+v*26+Vector((1,0,5)),mid,33),
    ("Interior",a+u*1.3,b,20)]:
    cam.location=eye
    cam.rotation_euler=(target-eye).to_track_quat("-Z","Y").to_euler()
    cam.data.lens=lens
    scene.render.filepath=str(folder/("Skybridge-"+name+".png"))
    bpy.ops.render.render(write_still=True)
