"""Blender background review of the imported model. Leaves the saved scene intact."""
import bpy
from pathlib import Path
from mathutils import Vector

scene = bpy.context.scene
out = Path(bpy.data.filepath).parent
walls = bpy.data.collections["block_b_part"]
for obj in scene.objects:
    if obj.type in ("MESH","CURVE") and obj.name not in walls.objects and obj.name!="Display ground":
        obj.hide_render = True
    if obj.type == "LIGHT" and obj.data.type == "SUN":
        obj.rotation_euler = Vector((-1,.22,-1.25)).to_track_quat("-Z","Y").to_euler()
        obj.data.angle = .16
        obj.data.energy = 4.2

bounds = [obj.matrix_world @ v.co for obj in walls.objects for v in obj.data.vertices]
center = Vector([(min(p[i] for p in bounds)+max(p[i] for p in bounds))/2 for i in range(3)])
ground = bpy.data.objects["Display ground"].active_material
ground.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (.115,.16,.19,1)
scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (.46,.55,.68,1)
scene.render.resolution_x = 1440
scene.render.resolution_y = 960
scene.cycles.samples = 10
scene.render.use_stamp = False
cam = scene.camera
cam.data.type = "ORTHO"
cam.data.ortho_scale = 66
cam.location = center+Vector((100,17,16))
cam.rotation_euler = (center-cam.location).to_track_quat("-Z","Y").to_euler()
scene.render.filepath = str(out/"Block-B-detail.png")
bpy.ops.render.render(write_still=True)
