"""Review cut for the packed Garden Court scene. No edits to the saved .blend."""
from pathlib import Path
import sys
import json
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import world

dest=Path(sys.argv[-1]).resolve()
dest.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
scenario=json.loads(scene["manifest"])["scenario_id"]
parking=scenario=="6ef547ac4411515641e9d798"
if parking:
    # Soft fill from the light strips over the civic parking aisle.
    for x in (10,18,26,34,42):
        light=bpy.data.lights.new("Aisle fill","AREA")
        light.energy=225
        light.size=4.2
        light.color=(1,.94,.87)
        obj=bpy.data.objects.new("Aisle fill",light)
        scene.collection.objects.link(obj)
        obj.location=world(x,33,3.45)
assert parking or scenario=="d0af314b38c51c7a64f97dc3"
assert sum("feature_id" in o for o in scene.objects)==447
cfg=bpy.context.preferences.addons["cycles"].preferences
cfg.compute_device_type="OPTIX"
cfg.refresh_devices()
for dev in cfg.devices:
    dev.use=dev.type=="OPTIX"
scene.cycles.device="GPU"
scene.cycles.samples=5
scene.cycles.max_bounces=3
scene.cycles.use_denoising=True
scene.cycles.denoiser="OPTIX"
scene.cycles.use_animated_seed=False
r=scene.render
r.use_persistent_data=True
r.resolution_percentage=100
r.resolution_x,r.resolution_y=1280,720
r.fps=24
r.image_settings.file_format="PNG"
r.image_settings.color_mode="RGB"
r.image_settings.compression=12
r.stamp_font_size=14
cam=scene.camera
cam.data.clip_start=.045
scene.frame_start=1
scene.frame_end=240

def pose(frame):
    if parking:
        if frame<=60:
            t=(frame-1)/59
            return (52-24*t,142-45*t,132-41*t),(12+10*t,12+6*t,3),32,0
        if frame<=120:
            t=(frame-61)/59
            return (7+8*t,23.25,1.63),(16+6*t,28,1.97),18,.11
        if frame<=192:
            t=(frame-121)/71
            return (15+10*t,36.8,1.52),(25+5*t,28,1.4),22,0
        t=(frame-193)/47
        return (-2.32,-5.23+2.5*t,1.65),(-14-2*t,22,2.2),21,.11
    if frame<=84:
        t=(frame-1)/83
        return (-80-24*t,164-46*t,266-75*t),(-45+13*t,-6+6*t,2),35-3*t,0
    if frame<=144:
        t=(frame-85)/59
        return (-24+10*t,-39+19*t,32-12*t),(-7+4*t,9+4*t,5),25,.01
    t=(frame-145)/95
    return (-2.32,-5.23+5.1*t,1.65),(-14-5*t,22,2.2),21,.11

for i in range(1,241):
    pos,target,lens,shift=pose(i)
    cam.location=world(*pos)
    cam.rotation_euler=(world(*target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.lens=lens
    cam.data.shift_y=shift
    for attr in ("location","rotation_euler"):
        cam.keyframe_insert(data_path=attr,frame=i)
    for attr in ("lens","shift_y"):
        cam.data.keyframe_insert(data_path=attr,frame=i)
r.filepath=str(dest/"shot-")
r.use_overwrite=False
if "--deck-only" in sys.argv:
    scene.frame_start=61
    scene.frame_end=192
    r.use_overwrite=True
bpy.ops.render.render(animation=True)
