"""Illustrative open podium, columns, painted bays and original vehicle meshes."""
import bpy
import random
from math import pi,atan2,ceil
from studio import Batch, V, X,Y,Z,mat,instance


def vehicle(paint,m,high):
    b=Batch()
    def shell(profiles,material):
        def outline(x,y,z):
            return [V((x*a,y*c,z)) for a,c in
                    [(-.82,-1),(.82,-1),(1,-.89),(1,.89),(.82,1),(-.82,1),(-1,.89),(-1,-.89)]]
        for p,q in zip(profiles,profiles[1:]):
            b.add(outline(*p)+outline(*q),
                  [(i,(i+1)%8,8+(i+1)%8,8+i) for i in range(8)],material)
        b.add(outline(*profiles[-1]),[tuple(range(8))],material)
    roof=1.66 if high else 1.47
    shell([(.82,2.15,.18),(.90,2.29,.4),(.92,2.28,.71),(.86,2.06,.89),
           (.85,1.54,.96)],paint)
    shell([(.85,1.54,.96),(.72,1.08,roof-.08)],m["window"])
    shell([(.73,1.09,roof-.08),(.68,1,roof)],paint)
    for side in (-1,1):
        for x in (-.59,.59):
            b.block(V((x,side*2.253,.656)),X*.46,Y*.09,Z*.12,m["red" if side==1 else "light"])
        b.block(V((0,side*2.285,.41)),X*.39,Y*.025,Z*.116,m["white"])
        b.block(V((0,side*2.275,.565)),X*.82,Y*.04,Z*.13,m["tyre"])
        b.block(V((side*.785,0,(roof+.92)/2)),X*.15,Y*.094,Z*(roof-.98),m["tyre"])
        b.block(V((side*.94,-.81,1.02)),X*.25,Y*.16,Z*.12,paint)
        for y in (-1.42,1.42):
            center=V((0,y,.36))
            for radius,offset,material in [(.36,.965,"tyre"),(.23,.975,"silver"),(.116,.982,"tyre"),(.06,.988,"silver")]:
                p=center+X*side*offset
                b.rod(p-X*side*.21,p,radius,radius,m[material],20)
                b.rod(p,p+X*side*.003,radius,0,m[material],20)
    return b.mesh("Parked vehicle")


def build(job,scene,group,basic):
    rng=random.Random(227)
    colors=["f0f1ee","9baeb6","e6dfd7","293c53","b53327","f3f1ef","45494d","215362"]
    m={k:mat(k,v,.35 if k!="tyre" else .7) for k,v in dict(
        white="fafafa",silver="bac6cc",tyre="17191d",window="162733",light="d1ebff",red="ff3525",
        deck="676d71",concrete="d4cebd",gold="ffb41b",green="00665b",steel="323a40").items()}
    cars=[vehicle(mat("Auto finish "+code,code,.18,.43),m,i%3==1) for i,code in enumerate(colors)]
    m["light"].node_tree.nodes.get("Principled BSDF").inputs["Emission Color"].default_value=(1,.95,.8,1)
    m["light"].node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value=5
    source={o["feature_id"]:o for o in scene.objects if "feature_id" in o}
    for row in job["objects"]:
        if "bays" not in row:continue
        obj=source[row["id"]]
        p=row["meta"]
        n=p["parking_levels"]
        pitch=p["height_m"]/p["floors"]
        group_name="Parking | "+row["id"]
        col=group(group_name)
        obj.hide_render=True
        obj.hide_set(True)
        def slab(label,lo,hi,material):
            copy=obj.copy();copy.data=obj.data.copy()
            del copy["feature_id"]
            copy.name=label
            for vertex in copy.data.vertices:
                vertex.co.z=hi if vertex.co.z>row["low"] else lo
            copy.data.materials[0]=m[material]
            col.objects.link(copy)
            copy.hide_set(False);copy.hide_render=False
        if basic and n<p["floors"]:
            slab("Upper storeys",pitch*n,row["high"],"concrete")
        ring=[V((*pt,0)) for pt in row["ring"]]
        for j in range(n):
            z=pitch*j
            top=z+pitch
            slab("Deck "+str(j+1),z-.01,z+.015,"deck")
            slab("Soffit",top-.24,top,"concrete")
            batch=Batch()
            for a,b in zip(ring,ring[1:]+ring[:1]):
                u=(b-a).normalized()
                v=Z.cross(u)
                span=(b-a).length
                mid=(a+b)/2
                for h,d,t,matkey in [(top-.3,.65,.6,"concrete"),(top-.61,.69,.08,"green")]:
                    batch.block(mid+Z*h,u*span,v*d,Z*t,m[matkey])
                if j:
                    for h in (.24,.61,.98):
                        batch.block(mid+Z*(z+h),u*span,v*.12,Z*.1,m["steel"])
                for i in range(ceil(span/7.8)):
                    center=a+u*i*span/ceil(span/7.8)+v*.29
                    batch.block(center+Z*(z+pitch/2),u*.46,v*.46,Z*pitch,m["concrete"])
                    for h,t,c in [(.45,.9,"green"),(.985,.14,"gold")]:
                        batch.block(center+Z*(z+h),u*.47,v*.47,Z*t,m[c])
            # Keep the civic frontage between the gardens legible at pedestrian height.
            shown=0
            for i,(x,y,ux,uy) in enumerate(row["bays"]):
                u=V((ux,uy,0));v=Z.cross(u)
                center=V((x,y,z+.017))
                for side in (-1,1):
                    batch.block(center+u*1.47*side,u*.057,v*5.55,Z*.008,m["white"])
                for t in [-.42,.42]:
                    batch.block(center+u*t-v*2.08+Z*.07,u*.69,v*.14,Z*.14,m["gold"])
                batch.block(center+Z*(pitch-.28),u*1.4,v*.13,Z*.06,m["light"])
                if i%6==2 or shown >= (p["spaces_per_floor"] if p["spaces_per_floor"] is not None else 30):
                    continue
                instance(rng.choice(cars),col,center+u*rng.uniform(-.12,.12),1,
                         atan2(uy,ux)+(pi if i%4==0 else 0))
                shown+=1
            instance(batch.mesh("Parking markings and columns"),col)
    scene["parking_note"]="Illustrative parked cars, not a capacity count or engineered parking layout."
