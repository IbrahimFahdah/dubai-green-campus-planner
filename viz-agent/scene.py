"""Blender-only Phase 1 scene for the synthetic fixture."""
import json
import math
import sys
from pathlib import Path
from time import perf_counter

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

folder = Path(sys.argv[-1])
items = json.loads((folder / "objects.json").read_text("utf8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.max_bounces = 2
scene.cycles.use_denoising = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.resolution_percentage = 100
scene.render.fps = 12
scene.frame_start, scene.frame_end = 1, 60
scene.world = bpy.data.worlds.new("Sky")
scene.world.color = (0.55, 0.68, 0.85)
bpy.ops.object.light_add(type="SUN", rotation=(0.55, -0.65, -0.2))
sun = bpy.context.object.data
sun.energy, sun.angle, sun.color = 3.5, 0.12, (1, 0.88, 0.72)


def material(name, rgb):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = .48
    return mat


sand = material("Limestone", (0.85, 0.72, 0.51))
ivory = material("Pale concrete", (0.95, 0.91, 0.78))
glass = material("Blue glazing", (0.045, 0.21, 0.26))
asphalt = material("Asphalt", (0.09, 0.12, 0.15))
grass = material("Planting", (0.28, 0.48, 0.18))
solar = material("PV", (0.025, 0.08, 0.19))
bronze = material("Bronze", (0.51, 0.24, 0.07))
leaves = [material("Foliage", color) for color in
          [(0.09, 0.31, 0.14), (0.26, 0.43, 0.08), (0.07, 0.25, 0.16)]]


def prism(name, ring, low, high, mat):
    n = len(ring)
    mesh = bpy.data.meshes.new(name)
    verts = [(x, y, z) for z in (low, high) for x, y in ring]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def box(x, y, w, d, low, high, mat):
    prism("Detail", [(x,y), (x+w,y), (x+w,y+d), (x,y+d)], low, high, mat)


box(-300, -300, 700, 700, -1, -0.09, material("Model base", (0.56, 0.53, 0.46)))
objects = {}
for item in items:
    key, p, ring = item["id"], item["props"], item["ring"]
    kind = p["kind"]
    low, high = item["z"]
    mat = dict(site=sand, building=glass, headquarters=ivory, road=asphalt,
               planting=grass, solar_canopy=solar, bridge=bronze)[kind]
    objects[key] = prism(key, ring, low, high, mat)
    x, y = ring[0]
    if kind in ("building", "headquarters"):
        w, d = ring[2][0]-x, ring[2][1]-y
        step = (high-low) / p["floors"]
        for i in range(p["floors"]):
            z = low + i*step
            if kind == "building":
                box(x-.05, y-.05, w+.1, d+.1, z, z+.48, ivory)
            else:
                box(x-.04, y-.04, w+.08, d+.08, z+.9, z+step-.6, glass)
        for i in range(1, int(w), 3):
            box(x+i, y-.12, .33, d+.24, low, high-.45, sand)
        for i in range(1, int(d), 3):
            box(x-.12, y+i, w+.24, .33, low, high-.45, sand)
        objects[key].data.materials.append(ivory)
        objects[key].data.polygons[1].material_index = 1
        box(x-.15, y-.15, w+.3, d+.3, high-.45, high-.01, ivory)
    elif kind == "planting":
        for i in range(12):
            a, b = x+4+8*(i%3), y+5+10*(i//3)
            box(a-.15, b-.15, .3, .3, high, 3, bronze)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=2.5+.35*(i%3),
                                                  location=(a,b,4+i%2))
            bpy.context.object.data.materials.append(leaves[(i+i//3)%3])
    elif kind == "solar_canopy":
        for a in (x+1, x+10, x+19):
            for b in (y+1, y+5):
                box(a,b,.22,.22,0,low,bronze)
        for i in range(1,10):
            box(x+i*2,y,.055,6,high,high+.015,ivory)
    elif kind == "bridge":
        prism("Enclosure", ring, high, high+3, glass)
        prism("Bridge roof", ring, high+3, high+3.25, ivory)
        for i in range(1, 20):
            box(x+i*2,y-.05,.14,4.1,high,high+3,bronze)
    elif kind == "road":
        for i in range(10):
            box(x+5.92,y+2+i*8,.16,4,high,high+.01,ivory)

bpy.ops.object.camera_add()
camera = scene.camera = bpy.context.object
camera.data.lens = 45
camera.data.clip_end = 1000
for frame in range(1, 61):
    angle = -.48 + .76*(frame-1)/59
    camera.location = (70+203*math.sin(angle), 30-203*math.cos(angle), 124)
    camera.rotation_euler = (Vector((70,30,4))-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.keyframe_insert(data_path="location", frame=frame)
    camera.keyframe_insert(data_path="rotation_euler", frame=frame)

scene.render.resolution_x, scene.render.resolution_y = 640, 360
actual = {}
for key, obj in objects.items():
    actual[key] = [list(obj.matrix_world @ v.co) for v in obj.data.vertices]
for frame in range(1,61):
    scene.frame_set(frame)
    for vertices in actual.values():
        for v in vertices:
            u, t, depth = world_to_camera_view(scene, camera, Vector(v))
            if not (.01 < u < .99 and .09 < t < .99 and depth > 0):
                raise ValueError(f"Framing error {frame}: {u}, {t}")
(folder / "mesh.json").write_text(json.dumps(actual))
start = perf_counter()
scene.frame_set(9)
scene.cycles.samples = 16
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.filepath = str(folder / "still.png")
bpy.ops.render.render(write_still=True)
middle = perf_counter()
scene.render.resolution_x, scene.render.resolution_y = 640, 360
scene.cycles.samples = 3
scene.render.filepath = str(folder / "frame_")
bpy.ops.render.render(animation=True)
(folder / "timing.json").write_text(json.dumps(dict(blender=bpy.app.version_string,
    still_seconds=middle-start, animation_seconds=perf_counter()-middle)))
