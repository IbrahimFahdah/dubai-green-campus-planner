"""Compile optional, lightweight presentation layers in memory, leaving P6 intact."""
import bpy
from pathlib import Path
scene=bpy.context.scene
scene.frame_set(73)
folder=Path(__file__).resolve().parents[1]/"planner-ui/public"
folder.mkdir(exist_ok=True)
bpy.ops.object.select_all(action="DESELECT")
selected=[]
for collection in bpy.data.collections:
    if not collection.name.startswith(("P6 | People","P6 | 19b")):continue
    for obj in collection.objects:
        if obj.type!="MESH":continue
        layer="Traffic" if "19b" in collection.name else "Bridge" if obj.parent.location.z>5 else "Landscape"
        matrix=obj.matrix_world.copy()
        obj.parent=None
        obj.matrix_world=matrix
        obj.name=layer+"_"+obj.name
        obj["displayLayer"]=layer
        selected.append(obj)
        obj.select_set(True)
        modifier=obj.modifiers.new("Browser detail","DECIMATE")
        modifier.ratio=.28 if layer=="Traffic" else .14
seen=set()
for obj in selected:
    for mat in obj.data.materials:
        if mat in seen or not mat.node_tree:continue
        seen.add(mat)
        for node in mat.node_tree.nodes:
            if node.type!="BSDF_PRINCIPLED":continue
            for key in ("Normal","Metallic","Roughness"):
                for link in list(node.inputs[key].links):
                    mat.node_tree.links.remove(link)
            node.inputs["Metallic"].default_value=.32 if obj["displayLayer"]=="Traffic" else 0
            node.inputs["Roughness"].default_value=.38 if obj["displayLayer"]=="Traffic" else .74
for image in bpy.data.images:
    if image.filepath or not image.packed_file:continue
    w,h=image.size
    if max(w,h)>512:
        scale=512/max(w,h)
        image.scale(int(w*scale),int(h*scale))
path=folder/"garden-cast.glb"
bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_apply=True,
    export_image_format="JPEG",export_jpeg_quality=80,export_animations=False,export_extras=True)
print("Presentation meshes",len(selected),"size",path.stat().st_size)
