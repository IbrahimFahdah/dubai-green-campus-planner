"""Render review stills only. The presentation file remains unchanged."""
import bpy
from pathlib import Path
import sys
import json
from time import perf_counter

scene=bpy.context.scene
out=Path(bpy.data.filepath).parent
prefs=bpy.context.preferences.addons["cycles"].preferences
device="CPU"
for mode in ("OPTIX","CUDA"):
    try:
        prefs.compute_device_type=mode
        prefs.refresh_devices()
        available=[d for d in prefs.devices if d.type==mode]
        if available:
            for d in prefs.devices:d.use=d.type==mode
            scene.cycles.device="GPU"
            device=available[0].name+" "+mode
            break
    except (RuntimeError,TypeError):
        continue
names=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
draft="draft" in names
if draft:
    scene.cycles.samples=4
    scene.render.resolution_percentage=55
    names.remove("draft")
results={"device":device}
scene.frame_set(73)
for name in names or ["Courtyard","Crossing","Seating","Campus","Promenade","Parking"]:
    scene.camera=bpy.data.objects["P6 "+name]
    scene.render.filepath=str(out/(name+("-proof" if draft else "")+".png"))
    start=perf_counter()
    bpy.ops.render.render(write_still=True)
    results[name]=round(perf_counter()-start,2)
(out/("proof.json" if draft else "renders.json")).write_text(json.dumps(results,indent=2))
