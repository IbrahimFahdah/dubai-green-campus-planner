"""P7 presentation motion. All objects are local copies of the P6 stage."""
import math
import bpy
import numpy as np
from mathutils import Vector as V
from studio import world, Batch, mat, X, Y, Z, instance

def smooth(v):
    t=np.clip(v,0,1)
    return t*t*(3-2*t)

def walk(root,origin,yaw,first,last,period,step,offsets,briefcase=False):
    """Bake a cyclic stance/swing deformation. Feet stay planted during stance."""
    mesh=root.children[0]
    mesh.data=mesh.data.copy()
    xyz=np.array([v.co[:] for v in mesh.data.vertices])
    x,y,z=xyz.T
    half=np.where(x<0,0,1)
    body=smooth((z-.7)/.19)
    arm=smooth((abs(x)-.118)/.08)*smooth((z-.56)/.19)*smooth((1.49-z)/.28)
    if briefcase:
        case=smooth((-x-.15)/.04)*smooth((1.05-z)/.18)
        arm=np.maximum(arm,case)
        body=np.maximum(body,case)
    knee=smooth((z-.12)/.34)
    hip=smooth((z-.46)/.4)
    # Account for the baked split stance, retaining the shoe and clothing geometry.
    ankle=np.array(offsets[0])[half]
    joint=np.array(offsets[1])[half]
    rest=ankle*(1-knee)+joint*knee*(1-hip)
    mesh.shape_key_add(name="Rest")
    for i in range(period):
        phase=(i/period+half*.5)%1
        swing=smooth(2*phase-1)
        foot=step*(2*phase-.5-2*swing)
        lift=.115*np.sin(np.pi*np.maximum(phase*2-1,0))**2
        rise=.028*(1-math.cos(4*math.pi*i/period))*.5
        # Sagittal two-link knee, using the ankle travel and swing height.
        span=.76+rise-lift
        bend=np.sqrt(np.maximum(.403**2-(span**2+foot**2)*.25,0))
        mid=foot*.5-bend*.76
        pose=xyz.copy()
        pose[:,1]+=(1-body)*((1-knee)*foot+knee*(1-hip)*(mid+.09)-rest)
        pose[:,2]+=lift*(1-knee*.55)*(1-body)+rise*(.45*knee+.55*body)
        pose[:,0]+=.028*math.sin(2*math.pi*i/period)*body
        pose[:,1]+=arm*(.135*np.cos(phase*2*math.pi)-np.array(offsets[2])[half])
        key=mesh.shape_key_add(name="Stride %02d"%i,from_mix=False)
        key.data.foreach_set("co",pose.astype(np.float32).ravel())
        for f in range(first+i,last+period,period):
            for delta,value in ((-1,0),(0,1),(1,0)):
                key.value=value;key.keyframe_insert(data_path="value",frame=f+delta)
    root.rotation_euler.z=yaw
    direction=V((math.sin(yaw),-math.cos(yaw),0))
    for f in range(first,last+1):
        root.location=origin+direction*((f-first)*step*2/period)
        root.keyframe_insert(data_path="location",frame=f)

def animate(scene):
    # Arm swing and two strides on the shaded north walk.
    group=bpy.data.collections["P6 | People | posed"]
    roots={o.name:o for o in group.objects if o.type=="EMPTY"}
    walk(roots["businessman-with-briefcase"],world(-.76,13,.026),math.radians(-23),
         325,457,26,.565,((.26,-.24),(.08,-.09),(.03,-.15)),True)
    walk(roots["female-office-worker"],world(.84,3.2,.026),math.radians(157),
         325,457,25,.53,((.01,.01),(.03,.02),(0,0)))
    # Keep the other pedestrians out of the primary camera lane.
    roots["walking-pedestrian-woman"].location=world(13,-7.6,.026)
    observer=next(o for k,o in roots.items() if k.startswith("crossing-step"))
    # Replace the frozen mid-stride pose for this shot with a moving pedestrian.
    for o in observer.children:o.hide_render=True;o.hide_set(True)
    passenger=bpy.data.objects.new("P7 | Bridge pedestrian",None)
    group.objects.link(passenger)
    figure=roots["female-office-worker"].children[0].copy()
    figure.data=figure.data.copy()
    figure.shape_key_clear()
    group.objects.link(figure)
    figure.parent=passenger
    walk(passenger,V((-36.6,52.5,8.003)),math.radians(-114),
         1,324,27,.51,((.01,.01),(.03,.02),(0,0)))
    lobby=bpy.data.collections.new("P7 | Office presentation")
    scene.collection.children.link(lobby)
    origin=V((-33.178,52.36,8))
    u=world(1,0);v=world(0,1)
    b=Batch()
    finish=mat("Jade wall","175446",.56)
    oak=mat("Pale timber","b58251",.4)
    b.block(origin+u*5.5+Z*1.87,u*.16,v*8,Z*3.74,finish)
    for side in [-1,1]:
        for j in range(16):
            b.block(origin+u*5.36+v*side*(1.45+j*.147)+Z*1.87,u*.14,v*.083,Z*3.74,oak)
    instance(b.mesh("Lobby screen"),lobby)
    text=bpy.data.curves.new("Proposed lobby sign","FONT")
    text.body="GARDEN COURT"
    text.align_x="CENTER";text.size=.34;text.extrude=.012;text.space_character=1.12
    text.materials.append(mat("Ivory lettering","faf1d9"))
    sign=bpy.data.objects.new("Lobby lettering",text)
    sign.location=origin+u*5.37+Z*1.68
    sign.rotation_euler=(-u).to_track_quat("Z","Y").to_euler()
    lobby.objects.link(sign)
    for j in range(7):
        lamp=bpy.data.lights.new("Interior wash","AREA")
        lamp.energy=32 if j<5 else 110
        lamp.shape="DISK";lamp.size=2.1
        lamp.color=(1,.9,.78)
        ob=bpy.data.objects.new(lamp.name,lamp)
        ob.location=origin+u*(-17+3.5*j)+Z*(2.96 if j<5 else 3.4)
        ob.visible_camera=ob.visible_glossy=ob.visible_transmission=False
        lobby.objects.link(ob)
    # Position moving hub faces over the baked wheel faces. Wheel travel is measured
    # from the P6 path and establishes angular displacement at the effective radius.
    wheels=bpy.data.collections.new("P7 | Rotating rims")
    scene.collection.children.link(wheels)
    rubber=mat("Sidewall","15171a",.74)
    alloy=mat("Machined spoke","b2b6ba",.28,.77)
    disk=mat("Brake","323439",.48,.4)
    for i,(front,rear,radius) in enumerate([(-1.45,1.29,.34),(-1.285,1.355,.36),(-1.54,1.335,.346)]):
        car=bpy.data.objects["Traffic %d"%i]
        shell=car.children[0]
        coords=np.array([v.co[:] for v in shell.data.vertices])
        car.animation_data_clear()
        from pathlib import Path
        import json
        path=json.loads((Path(__file__).resolve().parents[1]/"output/p6/stage.json").read_text())["traffic"][i]
        for start,end in [(1,193),(601,720)]:
            for f in range(start,end+1):
                x,y,a=path[f-start]
                car.location=(x,y,.008)
                car.rotation_euler.z=a
                car.keyframe_insert(data_path="location",frame=f)
                car.keyframe_insert(data_path="rotation_euler",frame=f)
        car["note"]="Illustrative motion along 19b. Rotating hub overlays."
        for station in (front,rear):
            for side in (-1,1):
                mask=((coords[:,1]-station)**2+(coords[:,2]-radius)**2 < (.8*radius)**2)
                edge=max(side*coords[mask,0])+.006
                b=Batch()
                for size,depth,finish in ((.94,.001,rubber),(.692,.005,alloy),(.64,.008,disk),(.15,.021,alloy)):
                    p=X*side*depth
                    b.rod(p,p+X*side*.001,radius*size,0,finish,36)
                for j in range(9):
                    a=math.tau*j/9
                    u=Y*math.cos(a)+Z*math.sin(a)
                    b.block(X*side*.015+u*(.38*radius),X*.01,u*(.54*radius),X.cross(u)*.022,alloy)
                hub=instance(b.mesh("Rolling hub"),wheels,(side*edge,station,radius))
                hub.parent=car
                for start,end in [(1,193),(601,720)]:
                    distance=0
                    for f in range(start,end+1):
                        if f>start:distance+=math.dist(path[f-start-1][:2],path[f-start][:2])
                        hub.rotation_euler.x=distance/radius
                        hub.keyframe_insert(data_path="rotation_euler",frame=f,index=0)
