"""Phase 5A • non-destructive architectural dressing for Garden Court."""
import bpy
from mathutils import Vector as V
from math import cos, sin, pi, radians, ceil, sqrt
import random
from time import perf_counter
from pathlib import Path

R=random.Random(931)
rand=R.uniform
Z=V((0,0,1))
X=V((1,0,0))
Y=V((0,1,0))
asset=Path(__file__).parent/"assets"
angle=radians(-23)


def world(x,y,z=0):
    return V((x*cos(angle)-y*sin(angle),x*sin(angle)+y*cos(angle),z))


def linear(hexcode):
    return [pow(int(hexcode[i:i+2],16)/255,2.2) for i in (0,2,4)]+[1]


def mat(name,code,rough=.6,metal=0,texture=None,size=4,bump=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=linear(code)
    m.use_nodes=True
    tree=m.node_tree
    bs=tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=linear(code)
    bs.inputs["Metallic"].default_value=metal
    bs.inputs["Roughness"].default_value=rough
    if texture or bump:
        co=tree.nodes.new("ShaderNodeTexCoord")
        if texture:
            tex=tree.nodes.new("ShaderNodeTexImage")
            tex.image=bpy.data.images.load(str(asset/texture),check_existing=True)
            tex.projection="BOX"
            scale=tree.nodes.new("ShaderNodeVectorMath")
            scale.operation="SCALE"
            scale.inputs["Scale"].default_value=1/size
            tree.links.new(co.outputs["Object"],scale.inputs[0])
            tree.links.new(scale.outputs[0],tex.inputs[0])
        else:
            tex=tree.nodes.new("ShaderNodeTexNoise")
            tex.inputs["Scale"].default_value=size
            tex.inputs["Detail"].default_value=5
            tree.links.new(co.outputs["Object"],tex.inputs[0])
        mix=tree.nodes.new("ShaderNodeMixRGB")
        mix.inputs[0].default_value=.65 if texture else .42
        mix.inputs[1].default_value=linear(code)
        mix.blend_type="MIX" if texture else "MULTIPLY"
        tree.links.new(tex.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],bs.inputs["Base Color"])
        b=tree.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value=.32
        b.inputs["Distance"].default_value=bump
        tree.links.new(tex.outputs[0],b.inputs["Height"])
        tree.links.new(b.outputs[0],bs.inputs["Normal"])
    return m


class Batch:
    """Batch detail faces in world metres, keeping material indices."""
    def __init__(self):
        self.v=[]; self.f=[]; self.idx=[]; self.mats=[]
    def add(self,verts,faces,m):
        n=len(self.v)
        self.v.extend(verts)
        if m not in self.mats:self.mats.append(m)
        self.idx.extend([self.mats.index(m)]*len(faces))
        self.f.extend([tuple(n+j for j in face) for face in faces])
    def quad(self,a,b,c,d,m):
        self.add([a,b,c,d],[(0,1,2,3)],m)
    def block(self,p,a,b,c,m):
        a,b,c=a*.5,b*.5,c*.5
        self.add([p-a-b-c,p+a-b-c,p+a+b-c,p-a+b-c,p-a-b+c,p+a-b+c,p+a+b+c,p-a+b+c],
                 [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def rod(self,p,q,r,s,m,n=7):
        direction=(q-p).normalized()
        u=direction.orthogonal().normalized()
        v=direction.cross(u)
        circle=[u*cos(2*pi*i/n)+v*sin(2*pi*i/n) for i in range(n)]
        self.add([p+r*t for t in circle]+[q+s*t for t in circle],
                 [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
    def mesh(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        for m in self.mats:mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index",self.idx)
        mesh.update()
        return mesh


def instance(mesh,collection,pos=(0,0,0),scale=1,rotation=0):
    obj=bpy.data.objects.new(mesh.name,mesh)
    collection.objects.link(obj)
    obj.location=pos
    obj.scale=(scale,)*3
    obj.rotation_euler.z=rotation
    return obj


def walls(row,mats,group):
    ring=[V((*p,0)) for p in row["ring"]]
    height=row["high"]
    count=row["meta"]["floors"]
    pitch=height/count
    batch=Batch()
    for a,b in zip(ring,ring[1:]+ring[:1]):
        axis=(b-a).normalized()
        out=axis.cross(Z)
        length=(b-a).length
        bays=max(1,round(length/1.55))
        width=length/bays
        def box(x,d,z,w,depth,h,m):
            batch.block(a+x*axis+d*out+Z*z,axis*w,out*depth,Z*h,mats[m])
        base=row["meta"].get("parking_levels",0)
        for j in range(base,count):
            z=j*pitch
            box(length/2,.22,z+pitch-.28,length+.46,.5,.56,"travertine")
            box(length/2,.25,z+pitch-.6,length+.49,.56,.08,"gold")
            box(length/2,.1,z+.13,length+.18,.26,.26,"frame")
            box(length/2,.06,z+pitch*.72,length,.13,.065,"frame")
            for i in range(bays):
                x=width*(i+.5)
                box(x,.012,z+pitch*.5,width-.03,.02,pitch-.15,"glass"+str(R.randrange(4)))
                box(x-width/2,.06,z+pitch*.49,.075,.14,pitch-.1,"frame")
                if j and i%2==0:
                    for offset in [-.16,0,.16]:
                        box(x+offset,.36,z+pitch*.46,.06,.67,pitch-.55,"gold")
                if not j and i%3==0:
                    box(x,.23,pitch*.44,.46,.48,pitch-.54,"travertine")
        box(length/2,-.16,height-.42,length,.32,.84,"cream")
        box(length/2,-.16,height-.055,length+.06,.4,.11,"travertine")
        box(length/2,-.58,height-.68,length,.34,.08,"frame")
        if not base:
            for i in range(1,bays,2):
                box(i*width,.23,pitch*.63,.08,.4,.07,"gold")
        # Inset roof screen trims and vertical reveals.
        for i in range(1,bays,4):
            box(i*width,.3,(height+pitch*base)/2,.2,.39,height-pitch*base,"cream")
    obj=instance(batch.mesh(row["id"]+" | fins and glazing"),group("Architecture"))
    bevel=obj.modifiers.new("Edges","BEVEL");bevel.width=.012;bevel.segments=2


def canopy(row,mats,group):
    a,b,c,d=[V((*v,0)) for v in row["ring"]]
    if (a-b).length<(b-c).length:a,b,c,d=b,c,d,a
    u,v=(b-a).normalized(),(d-a).normalized()
    length,width=(b-a).length,(d-a).length
    h=row["low"]
    frame=Batch()
    def beam(x,y,z,dx,dy,dz,m):
        frame.block(a+x*u+y*v+z*Z,dx*u,dy*v,dz*Z,mats[m])
    spans=ceil(length/7)
    for y in (.22,width-.22):
        beam(length/2,y,h-.12,length,.18,.24,"cream")
        for i in range(spans+1):
            x=.65+(length-1.3)*i/spans
            beam(x,y,(h-.2)/2,.15,.15,h-.2,"frame")
            for sign in (-1,1):
                p=a+x*u+y*v
                frame.rod(p+Z*(h-1.2),p+Z*(h-.2)+sign*.77*u,.069,.052,mats["gold"])
    for i in range(ceil(length/.18)):
        beam(i*.18,width/2,h-.06,.085,width,.12,"wood")
    for i in range(ceil(length/1.12)):
        beam(i*1.12,width/2,row["high"]+.008,.04,width,.017,"silver")
    for i in range(1,4):
        beam(length/2,i*width/4,row["high"]+.008,length,.035,.017,"silver")
    instance(frame.mesh("PV | supports and lamellae"),group("Architecture"))


def palm(mats):
    mesh=Batch()
    def trunk(t):return V((.18*t*t,.24*t,7.2*t))
    for i in range(44):
        a,b=trunk(i/44),trunk((i+1)/44)
        mesh.rod(a,b,.245,.22,mats["bark"],11)
        for j in range(8):
            theta=j*pi/4+i*.4
            e=V((cos(theta),sin(theta),0))
            side=e.cross(Z)
            p=a+e*.23
            mesh.quad(p-.095*side,p+Z*.13+e*.035,p+.095*side,p+e*.01-Z*.05,mats["bark"])
    for k in range(37):
        theta=2.4*k
        axis=V((cos(theta),sin(theta),0))
        side=axis.cross(Z)
        tilt=.12+k/37*1.22
        length=rand(3.5,4.5)
        def rib(t):
            return trunk(1)+axis*(length*cos(tilt)*t)+Z*(length*(sin(tilt)*t+.54*t-1.01*t*t))
        tone=mats["palm"+str(R.randrange(4))]
        for i in range(10):
            mesh.rod(rib(i/10),rib((i+1)/10),.043-i*.0038,.039-i*.0038,mats["olive"],4)
        for i in range(70):
            t=.1+i*.0126
            for sign in [-1,1]:
                p=rib(t+rand(0,.012))
                w=(.21+.48*sin(pi*t))*(1-.48*t)*rand(.8,1.22)
                vec=(side*sign+axis*rand(.3,.95)+Z*rand(-.5,.22))*w
                mid=p+vec*.49+Z*.09
                tip=p+vec-Z*.1
                mesh.quad(p,mid+.026*axis,tip,mid-.026*axis,tone)
    return mesh.mesh("Phoenix | pinnate crown")


def tree(mats):
    mesh=Batch()
    def branch(p,vec,r,level):
        end=p+vec
        mesh.rod(p,end,r,r*.53,mats["bark"],6)
        if level:
            for k in range(3):
                t=rand(0,6.28)
                branch(end,vec*.39+V((cos(t),sin(t),rand(.1,.85)))*(.36*level),r*.59,level-1)
        else:
            for _ in range(69):
                a=end+V((rand(-.61,.61),rand(-.61,.61),rand(-.29,.29)))
                t=rand(0,6.28)
                u=V((cos(t),sin(t),rand(-.5,.9)))*rand(.08,.23)
                v=V((-sin(t),cos(t),rand(-.65,.65)))*.072
                mesh.quad(a-u,a+v,a+u,a-v,mats["leaf"+str(R.randrange(4))])
    branch(V((0,0,0)),V((.18,-.11,2.25)),.18,5)
    return mesh.mesh("Acacia | spreading crown")


def tuft(mats,spiky=False):
    mesh=Batch()
    for i in range(68 if spiky else 105):
        t=rand(0,6.28);u=V((cos(t),sin(t),0));v=u.cross(Z)
        a=u*rand(0,.12)
        h=rand(.19,.72); w=rand(.007,.016) if not spiky else .043
        mid=a+Z*h*.65+u*rand(.09,.23)
        end=a+Z*h+u*rand(.2,.42)
        if not spiky:end-=Z*.16
        mesh.quad(a,mid+v*w,end,mid-v*w,mats[("palm" if spiky else "grass")+str(R.randrange(4))])
    return mesh.mesh("Rosette" if spiky else "Fountain grass")


def bridge(row,mats,group):
    deck=Batch()
    line=[V((*p,row["high"])) for p in row["alignment"]]
    half=row["meta"]["width_m"]/2
    for a,b in zip(line,line[1:]):
        u=(b-a).normalized()
        v=u.cross(Z)
        length=(b-a).length
        for sign in (-1,1):
            p=a+sign*(half-.09)*v
            deck.block(p+u*length/2+Z*.6,u*length,v*.055,Z*1.2,mats["glass1"])
            for h in (-.1,1.23,3.25):
                deck.block(p+u*length/2+Z*h,u*length,v*.21,Z*.18,mats["cream"])
            spans=ceil(length/2.8)
            for i in range(spans+1):
                deck.block(p+u*(.07+(length-.14)*i/spans)+Z*1.58,u*.12,v*.17,Z*3.16,mats["gold"])
        deck.block((a+b)/2+Z*3.29,u*length,v*half*2,Z*.16,mats["cream"])
    instance(deck.mesh("Link | proposed cover"),group("Architecture"))


def garden_details(mats,group):
    batch=Batch()
    u,v=world(1,0),world(0,1)
    def box(x,y,z,w,d,h,mat):
        batch.block(world(x,y,z),u*w,v*d,Z*h,mats[mat])
    # Seats in the paved strip beside the quiet garden.
    for x in (-4.52,4.52):
        for y in (3.5,10,16.5):
            for offset in (-1,1):
                box(x,y+offset,.2,.56,.15,.41,"frame")
            for i in range(7):
                box(x-.3+i*.1,y,.454,.086,2.85,.1,"wood")
            s=1 if x>0 else -1
            for offset in (-1,1):
                box(x+s*.28,y+offset,.64,.06,.07,.49,"frame")
            for i in range(3):
                box(x+s*.28,y,.64+i*.104,.06,2.85,.087,"wood")
    for border in [[(-28,-2),(-8,-2),(-5,1),(-5,22),(-28,22)],
                   [(5,1),(9,-2),(38,-2),(42,2),(42,22),(5,22)]]:
        for p,q in zip(border,border[1:]+border[:1]):
            a,b=world(*p),world(*q)
            batch.block((a+b)/2+.073*Z,b-a,(b-a).normalized().cross(Z)*.15,Z*.146,mats["travertine"])
    # Joint lines and bronze wayfinding strips across the north entrance plaza.
    for y in range(-5,57,2):
        box(0,y,.002,5,.013,.004,"frame")
    for x in (-2.4,-1.2,0,1.2,2.4):
        box(x,25,.002,.016,60,.004,"gold")
    for y in (1.8,7,14,20):
        for x in (-3,3):
            box(x,y,.31,.105,.105,.62,"frame")
            box(x,y,.61,.11,.11,.06,"cream")
            box(x,y,.668,.12,.12,.05,"frame")
    # Recessed service screens and grilles, below each exported roof datum.
    for x,y,w,d,h in [(-39,37,14,7,20),(51,37,16,7,12),(-8,-23,9,5,8)]:
        box(x,y,h-.53,w,d,.46,"travertine")
        for i in range(6):
            box(x,y-d*.36+i*d*.145,h-.22,w-.6,d*.12,.14,"silver")
            for j in range(4):
                box(x,y-d*.36+i*d*.145+(j-1.5)*d*.023,h-.14,w-.75,.065,.04,"frame")
    obj=instance(batch.mesh("Courtyard seats and roof screens"),group("Architecture"))
    bevel=obj.modifiers.new("Rounded arrises","BEVEL")
    bevel.width=.014;bevel.segments=2


def build(job,scene,group):
    import json
    if job["manifest"]["scenario_id"] not in ("d0af314b38c51c7a64f97dc3","6ef547ac4411515641e9d798"):
        raise ValueError("These camera positions are registered to the reviewed Garden Court ZIP only.")
    mats={"cream":mat("Ivory limestone","efdfc4",bump=.012,size=5),
          "travertine":mat("Pale travertine","e8d7bb",texture="stone.jpg",bump=.03,size=5),
          "pavers":mat("Courtyard pavers","d4c7b5",texture="tiles.jpg",bump=.032,size=5),
          "lawn":mat("Groundcover","59672e",size=5,bump=.045),
          "sand":mat("Fine aggregate","c3ad8d",size=5,bump=.04),
          "bark":mat("Palm bark","71563f",size=11,bump=.07),
          "wood":mat("Teak slats","ac6434",size=4,bump=.014),
          "frame":mat("Graphite frames","363334",.32,.45),
          "silver":mat("Aluminium","afb3ae",.25,.68),
          "gold":mat("Champagne anodized","d79855",.29,.56),
          "pv":mat("Solar cells","172d4c",.23,.55),
          "olive":mat("Leaf stem","ada04f")}
    for name,codes in {"palm":["476726","779633","596f28","849447"],
                       "grass":["c4b671","969d47","c9b56b","738641"],
                       "leaf":["49632a","7e9137","879e4d","6d812d"],
                       "glass":["749aa3","648591","87a0a4","51717a"]}.items():
        for i,c in enumerate(codes):
            key=name+str(i)
            mats[key]=mat(key,c,.065,.84) if name=="glass" else mat(key,c)
    original={obj["feature_id"]:obj for obj in scene.objects if "feature_id" in obj}
    for row in job["objects"]:
        obj=original[row["id"]]
        k=row["kind"]
        if k=="building":
            walls(row,mats,group)
            # Separate inset roof finish. Keep the original volume for validation.
            shell=obj.copy();shell.data=obj.data.copy()
            del shell["feature_id"]
            group("Architecture").objects.link(shell)
            shell.name=row["id"]+" | recessed roof finish"
            for vert in shell.data.vertices:
                if vert.co.z>0:vert.co.z-=.77
                else:vert.co.z=row["high"]*row["meta"].get("parking_levels",0)/row["meta"]["floors"]
            if row["meta"].get("parking_levels")==row["meta"]["floors"]:
                shell.hide_render=True
                shell.hide_set(True)
            shell.data.materials[0]=mats["pavers"]
            obj.hide_render=True
            obj.hide_set(True)
        if k=="solar_canopy":canopy(row,mats,group)
        if k=="bridge":bridge(row,mats,group)
        slot={"building":"cream","planting":"lawn","solar_canopy":"pv",
              "bridge":"cream","path":"pavers","site":"sand"}.get(k)
        if slot:obj.data.materials[0]=mats[slot]
        if k=="site":
            # Original site mesh is retained, paving beneath paths is offset for display.
            base=obj.copy();base.data=obj.data.copy()
            del base["feature_id"]
            base.name="Plaza paving"
            base.location.z=-.013
            group("Architecture").objects.link(base)
            base.hide_render=False
            base.hide_set(False)
            base.data.materials[0]=mats["pavers"]
    for obj in group("Road symbols | display only").objects:
        if obj.name=="site boundary":obj.hide_render=True
    bpy.data.objects["Display ground"].data.materials[0]=mats["sand"]
    garden_details(mats,group)
    models={"palm":[palm(mats) for _ in range(3)],"tree":[tree(mats) for _ in range(3)],
            "tuft":[tuft(mats)],"aloe":[tuft(mats,True)]}
    for kind,x,y,scale in job["plants"]:
        instance(R.choice(models[kind]),group("Garden | "+kind),(x,y,0),scale,rand(0,6.28))

    # Neighbour massing remains tied to mapped source heights.
    sun=next(o for o in scene.objects if o.type=="LIGHT")
    sun.rotation_euler=(-world(63,-55,58)).to_track_quat("-Z","Y").to_euler()
    sun.data.energy=3.8
    sun.data.color=(1,.82,.59)
    sun.data.angle=.06
    scene.world.use_nodes=True
    net=scene.world.node_tree
    env=net.nodes.new("ShaderNodeTexEnvironment")
    env.image=bpy.data.images.load(str(asset/"afternoon.hdr"))
    bg=net.nodes.get("Background")
    net.links.new(env.outputs[0],bg.inputs["Color"])
    bg.inputs["Strength"].default_value=.78
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=.45
    scene.render.resolution_x=1920
    scene.render.resolution_y=1200
    scene.render.resolution_percentage=50 if job["draft"] else 100
    scene.render.stamp_font_size=12 if job["draft"] else 19
    scene.cycles.samples=5 if job["draft"] else 48
    scene.cycles.max_bounces=5
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.028
    scene.cycles.sample_clamp_indirect=4
    scene.cycles.use_denoising=True
    preferences=bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX","CUDA"):
        try:
            preferences.compute_device_type=backend
            preferences.refresh_devices()
            devices=[d for d in preferences.devices if d.type==backend]
            if devices:
                for device in preferences.devices:device.use=device.type==backend
                scene.cycles.device="GPU"
                scene["device"]=devices[0].name+" "+backend
                break
        except (RuntimeError,TypeError):
            continue
    for name,pos,target,lens,shift in [
        ("Aerial",(-80,164,266),(-45,-6,2),37,0),
        ("Courtyard",(-2.1,-5.23,1.65),(-14,22,2.2),22,.13)]:
        data=bpy.data.cameras.new(name)
        data.lens=lens;data.shift_y=shift;data.clip_end=2300
        cam=bpy.data.objects.new(name,data)
        group("Views").objects.link(cam)
        cam.location=world(*pos)
        cam.rotation_euler=(world(*target)-cam.location).to_track_quat("-Z","Y").to_euler()
        if name=="Aerial":scene.camera=cam
    scene["illustration"]="Concept finishes, planting, shade structures and lighting. No surveyed clearance or simulated performance."
    bpy.ops.file.pack_all()


def render(folder,scene):
    times={}
    packed=sorted(im.name for im in bpy.data.images if im.packed_file)
    if not {"afternoon.hdr","tiles.jpg","stone.jpg"}.issubset(packed):
        raise ValueError("Scene textures did not pack")
    for name in ["Courtyard","Aerial"]:
        scene.camera=bpy.data.objects[name]
        scene.render.filepath=str(folder/("design-"+name+".png"))
        start=perf_counter()
        bpy.ops.render.render(write_still=True)
        times[name]=round(perf_counter()-start,2)
    return {"seconds":times,"device":scene.get("device","CPU"),"samples":scene.cycles.samples,
            "packed":packed,"vegetation_instances":sum(len(c.objects) for c in bpy.data.collections if c.name.startswith("Garden |"))}

