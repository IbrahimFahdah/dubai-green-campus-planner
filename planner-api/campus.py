"""Proposed display solids in local east/north metres, shared by both viewers."""
from math import ceil, sin, cos
from shapely.geometry import Polygon, LineString, Point, box
from shapely.affinity import translate, rotate
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points
from sun import screening

STONE,GLASS,METAL,WOOD = "#efe2c9","#3c7580","#244653","#ba7246"

def edges(g):
    pts = list(orient(g).exterior.coords)
    return [LineString([a,b]) for a,b in zip(pts,pts[1:]) if a!=b]

def frame(edge):
    (x,y),(a,b) = edge.coords
    u,v = (a-x)/edge.length,(b-y)/edge.length
    def rect(s,t,w,d):
        return Polygon([(x+i*u-j*v,y+i*v+j*u) for i,j in
                        [(s,t),(s+w,t),(s+w,t+d),(s,t+d)]])
    return rect

def grid(g,dx,dy):
    west,south,east,north=g.bounds
    for i in range(int((east-west)/dx)):
        for j in range(int((north-south)/dy)):
            yield west+i*dx,south+j*dy

def bridge(e,line,g,emit,props):
    z,w=e.height,e.width
    emit("Bridge","deck",g,max(0,z-.25),z,"#987562")
    emit("Bridge","lid",g,z+3.25,z+3.49,STONE)
    coords=list(line.coords)
    segments=[LineString([a,b]) for a,b in zip(coords,coords[1:]) if a!=b]
    for edge in segments:
        rect=frame(edge)
        L=edge.length
        count=max(1,ceil(L/2.4))
        for sign in (-1,1):
            t=sign*(w/2-.08)
            emit("Bridge","glass",rect(0,t-.025,L,.05),z+.23,z+3.22,"#79b3c0")
            for level,depth,color in ((.12,.22,METAL),(1.08,.055,WOOD),(2.88,.15,STONE),(3.13,.17,STONE)):
                emit("Bridge","rail",rect(0,t-.11,L,.22),z+level,z+level+depth,color)
            for i in range(count+1):
                emit("Bridge","rib",rect((L-.105)*i/count,t-.085,.105,.17),z,z+3.25,STONE)
            emit("Bridge","light",rect(0,t*.72-.04,L,.08),z+3.20,z+3.24,"#fff2bb")
        for i in range(count):
            emit("Bridge","beam",rect(i*L/count,-w/2,.13,w),z+3.02,z+3.2,METAL)
    for start,target in [(True,props["start_target"]),(False,props["end_target"])]:
        if target is None:
            continue
        edge=segments[0] if start else LineString(list(segments[-1].coords)[::-1])
        rect=frame(edge)
        emit("Bridge","landing",rect(.015,-w/2,min(1.8,edge.length*.45),w),z,z+.018,"#cd9349")
        for sign in (-1,1):
            emit("Bridge","portal",rect(.04,sign*w*.34-.08,.19,.16),z,z+2.7,WOOD)
        emit("Bridge","portal",rect(.04,-w*.34-.08,.19,w*.68+.16),z+2.7,z+2.92,WOOD)
        if not start:
            # Proposed door leaves on the deck side. The mapped facade stays intact.
            for sign in (-1,1):
                emit("Bridge","door study",rect(.07,sign*w*.16-w*.15,.045,w*.30),z+.03,z+2.67,GLASS)
                emit("Bridge","pull",rect(.13,sign*.14-.025,.06,.05),z+.85,z+1.4,STONE)

def parking(e,g,emit,basement):
    # Fit double-loaded straight aisles in the long-axis frame. Reserve
    # one full run for a potential ramp when a second level is requested.
    edge=max(edges(g),key=lambda a:a.length)
    rect=frame(edge)
    slots=0
    ramp=False
    rows=[]
    for j in range(0,200,17):
        runs=[]
        for i in range(int(edge.length/2.8)):
            x=.4+i*2.8
            if g.covers(rect(x,j+.2,2.8,16.5)):
                runs.append(x)
        if not runs:
            if j>edge.length: break
            continue
        rows.append((j,runs))
    connectors=set()
    for (j,runs),(next_j,next_runs) in zip(rows,rows[1:]):
        if next_j!=j+17: continue
        for x in runs:
            if all(any(abs(t-x-2.8*i)<.001 for t in row) for row in (runs,next_runs) for i in range(3)) and g.covers(rect(x,j+11.45,8.4,11)):
                emit("Parking","cross lane",rect(x,j+11.45,6.4,11),.025,.04,"#526366")
                emit("Parking","foot route",rect(x+6.4,j+5.45,2,17),.056,.062,"#289a86")
                if next_j==rows[-1][0]:
                    emit("Parking","foot route",rect(x+6.4,next_j+5.45,2,6),.056,.062,"#289a86")
                if j==0 and g.buffer(.0001).covers(rect(0,5.45,x+6.4,1.55)):
                    emit("Parking","foot route",rect(0,5.45,x+6.4,1.55),.056,.062,"#289a86")
                for i in range(3):
                    connectors.update([(j,round(x+2.8*i,2),1),(next_j,round(x+2.8*i,2),0)])
                break
    for j,runs in rows:
        for x in runs:
            emit("Parking","aisle",rect(x,j+5.45,2.8,6),.025,.04,"#526366")
            emit("Parking","stripe",rect(x,j+8.4,1.35,.1),.04,.055,"#ffcd66")
        reserve = (basement or e.parking_levels>1) and not ramp and len(runs)>=11 and runs[10]-runs[0]<28.01 and not any(
            (j,round(x,2),0) in connectors for x in runs[:11])
        if reserve:
            ramp=True
            emit("Parking","ramp reserve",rect(runs[0],j+.4,30.8,4.8),.03,.06,"#ce8644")
            for k in range(10):
                emit("Parking","stripe",rect(runs[0]+k*3+.5,j+1,.17,3.5),.06,.075,STONE)
        for k,x in enumerate(runs):
            for side_index,y in enumerate((j+.4,j+11.55)):
                if (j,round(x,2),side_index) in connectors: continue
                if reserve and k<11 and y==j+.4:
                    continue
                emit("Parking","bay",rect(x+.04,y,2.72,5),.022,.036,"#758788")
                emit("Parking","stripe",rect(x,y,.07,5),.036,.05,STONE)
                slots+=1
                if slots%4 and slots <= (e.spaces_per_floor if e.spaces_per_floor is not None else 30):
                    paint=["#e6ded1","#275873","#a75538","#eaeceb","#475458"][slots%5]
                    emit("Parking","car",rect(x+.46,y+.34,1.88,4.32),.2,.95,paint)
                    emit("Parking","car",rect(x+.56,y+1.1,1.68,2.45),.95,1.43,METAL)
                    emit("Parking","car",rect(x+.57,y+1.42,1.66,1.8),1.43,1.49,paint)
                    for side in (.39,2.22):
                        for end in (.78,3.63):
                            emit("Parking","wheel",rect(x+side,y+end,.18,.57),.05,.55,"#243138")
        # Extend to the wall only if there is a continuous strip.
        if j==0 and g.buffer(.0001).covers(rect(0,5.45,runs[0],6)):
            emit("Parking","entry lane",rect(0,5.45,runs[0],6),.026,.041,"#d6af61")
        exit_x=runs[-1]+2.8
        lo,hi=0,edge.length
        for _ in range(18):
            mid=(lo+hi)/2
            if g.covers(rect(exit_x,j+5.45,mid,6)): lo=mid
            else: hi=mid
        if lo>.01:
            emit("Parking","entry lane",rect(exit_x,j+5.45,lo,6),.026,.041,"#d6af61")
    return slots,ramp

def building(e,g,emit,paths,basement,links):
    pitch=e.height/e.floors
    walls=edges(g)
    door=min(walls,key=lambda a:a.interpolate(.5,normalized=True).distance(paths)) if paths else max(walls,key=lambda a:a.length)
    bays=0
    for level in range(e.floors):
        z=level*pitch
        is_park=level<e.parking_levels
        layer="Parking" if is_park else "Architecture"
        emit(layer,"floor",g,z-.18,z,"#44545a" if is_park else STONE)
        if is_park:
            access=[]
            def parking_emit(layer,kind,poly,*args):
                if kind in ("entry lane","foot route","ramp reserve"):
                    access.append(poly)
                emit(layer,kind,poly,*args)
            bays,_=parking(e,g,parking_emit,basement and level==0)
        for wall in walls:
            rect=frame(wall)
            L=wall.length
            count=max(1,ceil(L/(8 if is_park else 3.6)))
            openings=[]
            if not is_park:
                for pos,height,width in links:
                    s=wall.project(pos)
                    if (abs(z-height)>.001 or wall.distance(pos)>.001 or pitch<3.6 or
                            min(s,L-s)<width/2+.3): continue
                    openings.append((s-width*.34,s+width*.34))
                    lobby=rect(s-width/2,.14,width,4.5)
                    if g.covers(lobby):
                        emit(layer,"bridge lobby",lobby,z,z+.015,"#cd9349")
                        for side in (-1,1):
                            emit(layer,"lobby screen",rect(s+side*width/2,.14,.1,3.5),z,z+2.7,GLASS)
                cursor=0
                for a,b in sorted(openings)+[(L,L)]:
                    if a>cursor:
                        emit(layer,"window",rect(cursor,.03,a-cursor,.11),z,z+pitch*.89,GLASS)
                    if b>a:
                        emit(layer,"transom",rect(a,.03,b-a,.11),z+2.7,z+pitch*.89,GLASS)
                    cursor=max(cursor,b)
                emit(layer,"spandrel",rect(0,-.12,L,.36),z+pitch*.79,z+pitch,STONE)
                emit(layer,"shade fin",rect(0,-.38,L,.53),z+pitch*.77,z+pitch*.81,WOOD)
            for i in range(count):
                if any(a-.24<i*L/count<b for a,b in openings): continue
                column=rect(i*L/count,-.16,.23,.44)
                if is_park and any(column.intersects(a) for a in access): continue
                emit(layer,"column",column,z,z+pitch,STONE)
            if wall is door and level==0 and L>5:
                emit(layer,"entrance",rect(L/2-1.7,-.23,3.4,.23),z,z+pitch*.68,"#163944")
                emit(layer,"awning",rect(L/2-2.3,-1.8,4.6,2),z+pitch*.68,z+pitch*.73,WOOD)
    emit("Architecture","roof",g,e.height-.17,e.height,"#e5d7bb")
    for wall in walls:
        rect=frame(wall)
        emit("Architecture","parapet",rect(0,0,wall.length,.18),e.height,e.height+.8,STONE)
        if wall.length>14:
            planter=rect(2,.65,wall.length-4,1.45)
            if g.covers(planter):
                emit("Architecture","terrace",planter,e.height,e.height+.52,WOOD)
                emit("Architecture","hedge",planter.buffer(-.09),e.height+.52,e.height+1.04,"#688744")
    return bays

def campus(plan,items,rows,lines,site,context,reverse):
    origin=site.centroid
    local=lambda g:translate(g,-origin.x,-origin.y)
    parts=[]
    walks=[local(s) for k,s in items.values() if k=="path"]
    gardens=[local(s) for k,s in items.values() if k=="green"]
    from shapely import union_all
    paths=union_all(walks)
    counts={}
    for e,row in zip(plan.edits,rows):
        g=local(items[e.id][1])
        level=0
        offset=0
        def emit(layer,kind,poly,low,high,color):
            if poly.is_empty or poly.area<.000001: return
            if len(parts)>=12000: raise ValueError("Detail limit exceeded. Reduce the proposal size.")
            ring=list(dict.fromkeys((round(x,6),round(y,6)) for x,y in orient(poly).exterior.coords[:-1]))
            parts.append(dict(owner=e.id,layer=layer,kind=kind,ring=ring,low=round(low+offset,6),
                              high=round(high+offset,6),color=color,floor=level))
        if e.kind=="bridge":
            bridge(e,local(lines[e.id]),g,emit,row["properties"])
        elif e.kind=="building":
            def floor_emit(layer,kind,poly,low,high,color):
                nonlocal level,offset
                pitch=e.height/e.floors
                if kind=="floor":
                    level=round((high)/pitch)+1
                offset=(level-1)*pitch if layer=="Parking" and kind not in ("floor","column") else 0
                emit(layer,kind,poly,low,high,color)
                offset=0
            links=[(Point(local(lines[b.id]).coords[0]),b.height,b.width) for b,r in zip(plan.edits,rows)
                   if b.kind=="bridge" and r["properties"]["start_target"]==e.id and
                   items[b.id][1].intersection(items[e.id][1]).area<.001]
            count=building(e,g,floor_emit,paths,plan.levels,links)
            if e.parking_levels: counts[e.id]=count
        elif e.kind=="green":
            emit("Landscape","garden",g,-.06,.01,"#90ac65")
            for i,(x,y) in enumerate(grid(g,6,6)):
                c=Point(x+3+.71*sin(i*5+x),y+3+.68*cos(i*7+y))
                if not g.contains(c.buffer(2.15)): continue
                emit("Landscape","trunk",c.buffer(.17,quad_segs=2),0,3.1,"#8d6244")
                for r,z,h in ((1.55,2.55,3.4),(2.1,3.4,4.7),(1.44,4.7,5.45)):
                    emit("Landscape","crown",c.buffer(r,quad_segs=3),z,h,["#54824c","#749641","#3d7351"][i%3])
            if walks and g.distance(paths)<1:
                a,b=nearest_points(g,paths)
                center=g.buffer(-1.25)
                if not center.is_empty:
                    p=nearest_points(a,center)[1]
                    x,y=p.x,p.y
                    emit("Landscape","bench",box(x-1,y-.3,x+1,y+.3),.35,.49,WOOD)
                    for s in (-.75,.75):
                        emit("Landscape","bench",box(x+s-.08,y-.26,x+s+.08,y+.26),0,.35,METAL)
        elif e.kind=="path":
            emit("Landscape","paving",g,-.04,.025,"#d6b788")
        elif e.kind=="canopy":
            z=e.height
            emit("Solar","shade",g,z-.21,z,"#557184")
            from math import atan2,degrees
            wall=max(edges(g),key=lambda a:a.length)
            (x,y),(u,v)=wall.coords
            angle=degrees(atan2(v-y,u-x))
            flat=rotate(g,-angle,origin=(0,0))
            for a,b in grid(flat,2,1.1):
                panel=box(a+.035,b+.035,a+1.965,b+1.065)
                if flat.covers(panel):
                    emit("Solar","module",rotate(panel,angle,origin=(0,0)),z,z+.065,"#173953")
            for a,b in grid(flat,6,1):
                if b>flat.bounds[1]+.1: continue
                for t in (b+.22,flat.bounds[3]-.22):
                    post=box(a+.2,t-.08,a+.36,t+.08)
                    if flat.covers(post): emit("Solar","post",rotate(post,angle,origin=(0,0)),0,z,METAL)
    climate,shadow=screening(plan,parts,walks,gardens,[(local(g),lo,hi) for g,lo,hi in context])
    return dict(parts=parts,climate=climate,shadow=shadow,bays=counts,
                origin=reverse.transform(origin.x,origin.y))
