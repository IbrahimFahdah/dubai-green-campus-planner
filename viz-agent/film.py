"""Create a separate Garden Court film scene, render proofs or resume a numbered sequence."""
from pathlib import Path
import json, math, sys, bpy
from mathutils import Vector as V
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from studio import world,Z
from film_motion import animate

out=here.parent/"output/p7"
out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
r=s.render
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else ["proof"]
assert sum("feature_id" in o for o in s.objects)==2706
assert json.loads(s["manifest"])["content_sha256"]==json.loads((out.parent/"p6/verified.json").read_text())["source"]
s.frame_start=1;s.frame_end=720;r.fps=24
r.engine="CYCLES"
r.use_persistent_data=True
r.resolution_x=1280;r.resolution_y=720;r.resolution_percentage=100
r.image_settings.file_format="PNG";r.image_settings.color_mode="RGB";r.image_settings.compression=60
r.stamp_font_size=13
r.stamp_note_text="Garden Court   /   Conceptual AI-generated visualization   /   Not surveyed or approved"
r.use_stamp=True;r.use_stamp_note=True
s.cycles.samples=24;s.cycles.max_bounces=4
s.cycles.use_adaptive_sampling=False
s.cycles.use_denoising=True;s.cycles.use_animated_seed=False
prefs=bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type="OPTIX";prefs.refresh_devices()
assert any(d.type=="OPTIX" for d in prefs.devices)
for d in prefs.devices:d.use=d.type=="OPTIX"
s.cycles.device="GPU";s.cycles.denoiser="OPTIX"
cam=s.camera
cuts=[(1,144,"19b Street"),(145,324,"Bridge walk"),(325,456,"Courtyard"),
      (457,528,"Garden seating"),(529,600,"Civic podium"),(601,720,"Flyover")]

def camera_path(i):
    first,last,title=next(c for c in cuts if c[0]<=i<=c[1])
    t=(i-first)/(last-first)
    t=.64*t+.36*(3*t*t-2*t*t*t)
    if first==1:
        return V((-55+4.5*t,31+7*t,2.2+5.8*t)),V((-43,56,6+3.3*t)),25+1*t
    if first==145:
        a=V((-50.836,60.199,9.65));mid=V((-42.07,56.137,9.65));b=V((-33.178,52.36,9.65))
        def center(u):return a.lerp(mid,u*2) if u<.5 else mid.lerp(b,u*2-1)
        p=center(.092+.679*t)+V((.11,.23,.015*math.sin(t*math.tau*13)))
        return p,b+V((.0,.14,.06)),19.5
    if first==325:
        return world(-1.2+.9*t,-6.45+6.4*t,1.65),world(-4.5+4*t,18+t*3,2.77),23
    if first==457:
        return V((-37.85+2.1*t,-24.2-.6*t,1.46)),V((-36.55,-29.35,1)),36
    if first==529:
        return world(6.2+6*t,40.5,1.54),world(34,40.6,1.54),23
    return world(-79-37*t,68+69*t,57+91*t),world(-24+12*t,15-10*t,3),31+3*t

if args[0]=="proof":
    animate(s)
    cam=bpy.data.objects.new("P7 | Garden Court",bpy.data.cameras.new("Film lens"))
    s.collection.objects.link(cam);s.camera=cam
    cam.data.clip_start=.045;cam.data.clip_end=2800
    cam.rotation_mode="QUATERNION"
    for first,last,title in cuts:s.timeline_markers.new(title,frame=first)
    base=s.view_settings.exposure
    # Per-shot exposure offsets in stops, held constant within each cut.
    trim={"Civic podium":.45,"Flyover":-.55}
    track=[]
    for i in range(1,721):
        eye,look,lens=camera_path(i)
        cam.location=eye
        cam.rotation_quaternion=(look-eye).to_track_quat("-Z","Y")
        cam.data.lens=lens
        for key in ("location","rotation_quaternion"):cam.keyframe_insert(data_path=key,frame=i)
        cam.data.keyframe_insert(data_path="lens",frame=i)
        title=next(c[2] for c in cuts if c[0]<=i<=c[1])
        s.view_settings.exposure=base+trim.get(title,0)
        s.view_settings.keyframe_insert(data_path="exposure",frame=i)
        track.append(list(eye))
    (out/"track.json").write_text(json.dumps(dict(cuts=cuts,eyes=track)))
    s["presentation"]="P7 review film. Proposed access only. Illustrative planting, traffic and movement."
    s.frame_set(1)
    r.filepath="//frames/gc-"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"Garden-Court-Film.blend"),compress=True)
if args[0] in ("proof","check"):
    r.resolution_percentage=55
    r.stamp_font_size=9
    s.cycles.samples=3
    for i in [1,72,144,145,216,260,324,325,387,393,399,405,456,486,560,601,720]:
        s.frame_set(i)
        r.filepath=str(out/("proof-%03d.png"%i))
        bpy.ops.render.render(write_still=True)
else:
    assert cam.name=="P7 | Garden Court"
    r.use_overwrite=False
    r.filepath=str(out/"frames/gc-")
    s.frame_start=int(args[0]);s.frame_end=int(args[1])
    bpy.ops.render.render(animation=True)
