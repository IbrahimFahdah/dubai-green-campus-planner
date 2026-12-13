"""CC0 GLB import and linked casting in Blender. Local forward is -Y."""
from pathlib import Path
from mathutils import Vector
import bpy
import math

assets=Path(__file__).parent/"assets/p6"
cars={"silver-sedan-car":4.55,"white-crossover-suv":4.35,
      "navy-blue-luxury-sedan":4.79,"black-crossover-suv":4.4}
people={"businessman-with-briefcase":1.81,"female-office-worker":1.65,
        "walking-pedestrian-woman":1.69,"walking-pedestrian-man":1.78,
        "crossing-step-3d-person-walking-4235c1bb":1.68,
        "book-resting-in-lap-3d-person-resting-65ae56da":1.39}

def load(name):
    path=assets/(name+".glb")
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path),import_pack_images=True)
    bpy.context.view_layer.update()
    objects=set(bpy.data.objects)-before
    meshes=[]
    for o in sorted(objects,key=lambda x:x.name):
        if o.type=="MESH":
            data=o.data.copy()
            data.transform(o.matrix_world)
            meshes.append(data)
    for o in objects:
        bpy.data.objects.remove(o,do_unlink=True)
    bounds=[v.co for m in meshes for v in m.vertices]
    lo,hi=[Vector([f(v[i] for v in bounds) for i in range(3)]) for f in (min,max)]
    d=hi-lo
    scale=cars[name]/d.y if name in cars else people[name]/d.z
    center=(hi+lo)*.5
    center.z=lo.z
    from mathutils import Matrix
    for mesh in meshes:
        mesh.transform(Matrix.Scale(scale,4)@Matrix.Translation(-center))
    print("P6 asset",name,tuple(round(i,3) for i in d*scale))
    return meshes

def place(meshes,collection,label,loc,yaw=0):
    root=bpy.data.objects.new(label,None)
    root.empty_display_size=.15
    collection.objects.link(root)
    root.location=loc
    root.rotation_euler.z=yaw
    for m in meshes:
        o=bpy.data.objects.new(label+" | "+m.name,m)
        collection.objects.link(o)
        o.parent=root
    return root

if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    for i,name in enumerate([*cars,*people]):
        place(load(name),scene.collection,name,((i-1.5)*4 if i<4 else (i-6.5)*2.6,3 if i<4 else -2,0),.7 if i<4 else .15)
    bpy.ops.object.camera_add(location=(0,-28,12))
    cam=scene.camera=bpy.context.object
    cam.data.type="ORTHO"
    cam.data.ortho_scale=18
    cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.engine="CYCLES"
    scene.cycles.samples=3
    scene.world=bpy.data.worlds.new("Sky")
    scene.world.color=(.8,.8,.8)
    bpy.ops.object.light_add(type="SUN",rotation=(.45,-.5,-.24))
    bpy.context.object.data.energy=2
    scene.render.resolution_x=1440
    scene.render.resolution_y=610
    scene.render.filepath=str(Path(__file__).resolve().parents[1]/"output/p6/Cast.png")
    bpy.ops.render.render(write_still=True)
