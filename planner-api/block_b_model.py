"""Photo-derived display components. All ratios are visual estimates, never survey data."""
from shapely.affinity import affine_transform
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

IVORY = "#eee3cb"
GLASS = "#34464d"
FRAME = "#212d32"
ATRIUM = "#587178"


def facade(outline, roof):
    # Outer way 436235928. Local axes run from the common corner along
    # the two photographed elevations. Work in fractions of each mapped edge.
    points = list(outline.exterior.coords[:-1])
    if len(points) != 6 or len(outline.interiors) != 1:
        raise ValueError("Review Block B photo registration")
    x,y = points[4]
    a,d = points[3][0]-x, points[3][1]-y
    b,e = points[5][0]-x, points[5][1]-y
    det = a*e-b*d

    def local(pt):
        m,n = pt[0]-x,pt[1]-y
        return ((e*m-b*n)/det, (a*n-d*m)/det)

    ring = [local(p) for p in points]
    ring[3:] = [(1,0),(0,0),(0,1)]
    shell = Polygon(ring, [[local(p) for p in outline.interiors[0].coords]])

    def emit(shape, name, low, high, color):
        for p in getattr(shape,"geoms",[shape]):
            if p.area > 0:
                yield affine_transform(p,[a,b,d,e,x,y]), dict(
                    part=name, base=roof*low, top=roof*high, color=color, estimated=True)

    def panel(side,left,right,front,back):
        if side == 0:
            return box(left,front,right,back)
        return box(front,left,back,right)

    # First photo: roof y~80, grade y~353. The deep opening extends
    # from y~273 to y~169. Returns and reveals approximate the second view.
    sill,head = 80/273,184/273
    recess = .135
    bay = unary_union([panel(i,.068,.333,0,recess) for i in range(2)])
    for side in range(2):
        face = lambda l,r,f,t: panel(side,l,r,f,t)
        # Back glazing turns the corner inside the two open frames.
        yield from emit(face(recess,.333,recess-.004,recess),
                        "recess glazing",sill,head,ATRIUM)
        for j in range(1,5):
            u = recess+(.333-recess)*j/5
            yield from emit(face(u-.0015,u+.0015,recess-.008,recess-.004),
                            "atrium mullion",sill,head,FRAME)
        for j in range(1,4):
            z = sill+(head-sill)*j/4
            yield from emit(face(recess,.333,recess-.009,recess-.008),
                            "atrium transom",z-.002,z+.002,FRAME)

    # Recess the ground glazing and five horizontal ribbons behind the stone.
    # Only the two photographed sides receive window details.
    strips = [(0,25/273,.06,.96,12,.048),
              (41/273,57/273,.04,.97,24,.016)]
    strips += [((73+32*j)/273,(89+32*j)/273,.407,.975,15,.016)
               for j in range(4)]
    cuts = []
    for low,high,left,right,count,depth in strips:
        for side in range(2):
            face = lambda l,r,f,t: panel(side,l,r,f,t)
            cuts.append((low,high,face(left,right,0,depth)))
            yield from emit(face(left,right,depth-.004,depth),
                            "ribbon glazing" if low else "ground glazing",low,high,GLASS)
            for j in range(1,count):
                u = left+(right-left)*j/count
                yield from emit(face(u-.0018,u+.0018,depth-.008,depth-.004),
                                "window mullion",low,high,FRAME)
            if low:
                mid = (low+high)/2
                yield from emit(face(left,right,depth-.009,depth-.008),
                                "window transom",mid-.0016,mid+.0016,FRAME)

    # 24 bays across each face in the photographs. Narrow upper lights
    # and squarer lower lights have distinct jamb widths.
    for low,high,width in [(207/273,222/273,.030),(232/273,255/273,.019)]:
        for side in range(2):
            for j in range(24):
                u = .055+j*(.89/23)
                l,r = u-width/2,u+width/2
                cuts.append((low,high,panel(side,l,r,0,.014)))
                yield from emit(panel(side,l,r,.010,.014),"upper window",low,high,GLASS)

    # Slice at each change of profile. Subtract actual voids so window
    # planes never need to sit outside the mapped building.
    cuts.append((sill,head,bay))
    levels = sorted({0,1,*(z for lo,hi,_ in cuts for z in (lo,hi))})
    for lo,hi in zip(levels,levels[1:]):
        voids = [g for bottom,top,g in cuts if bottom <= lo and top >= hi]
        section = shell.difference(unary_union(voids)) if voids else shell
        yield from emit(section,"stone frame",lo,hi,IVORY)
