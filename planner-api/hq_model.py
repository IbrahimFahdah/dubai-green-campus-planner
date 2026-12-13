"""Display-only reconstruction from City Hall Complex, pp. 55–57.
See docs/hq-references.md for the drawing registration and limitations.
"""
from math import cos, sin, pi
from shapely.geometry import Polygon


def massing(outline):
    # The office wings meet at the east corner facing the parking lot.
    pts = list(outline.exterior.coords[:-1])
    north, east = max(pts, key=lambda p:p[1]), max(pts, key=lambda p:p[0])
    south, west = min(pts, key=lambda p:p[1]), min(pts, key=lambda p:p[0])
    if len(set((north, east, south, west))) != 4 or len(pts) != 4:
        raise ValueError("Review HQ drawing registration against changed OSM geometry")

    def xy(u, v):
        return tuple((1-u)*(1-v)*w + u*(1-v)*n + u*v*e + (1-u)*v*s
                     for w,n,e,s in zip(west,north,east,south))

    # Grade to roof / exterior span from the two published sections.
    roof = outline.length / 4 * ((280/540 + 278/521) / 2)

    def part(name, ring, bottom, top, color):
        return Polygon([xy(u,v) for u,v in ring]), dict(
            part=name, base=bottom*roof, top=top*roof, color=color, estimated=True)

    def rect(name, x, y, right, end, bottom, top, color):
        return part(name, [(x,y),(right,y),(right,end),(x,end)], bottom, top, color)

    # Seventh floor plan. Office depth ~131/430 and gallery depth ~30/430.
    wing = [(0,.695),(.695,.695),(.695,0),(1,0),(1,1),(0,1)]
    gallery = [(0,0),(.695,0),(.695,.07),(.07,.07),(.07,.695),(0,.695)]
    ivory, glass = "#f3e6cc", "#346665"
    # Slab lines read from the longitudinal section, measured above grade.
    levels = [0, 52, 85, 118, 151, 184, 217, 257]
    for lo, hi in zip(levels, levels[1:]):
        yield part("office", wing, lo/280, (hi-7)/280, glass)
        yield part("slab", wing, (hi-7)/280, hi/280, ivory)
    yield part("roof", wing, 257/280, 1, ivory)
    yield part("upper gallery", gallery, 217/280, 1, ivory)
    yield rect("corner support", 0,0,.07,.07,0,217/280,ivory)
    # Projected portion of the quarter-circle chamber within the HQ envelope.
    # Section and third-floor plan give radius and spring point approximately.
    for i in range(12):
        r = .33*cos(pi*i/24)
        arc = [(.27+r*cos(a*pi/48), .17+r*sin(a*pi/48)) for a in range(25)]
        yield part("chamber", [(.27,.17),*arc], .64*sin(i*pi/24),
                   .64*sin((i+1)*pi/24), "#92695a")
    yield rect("courtyard canopy", .07,.07,.695,.695,.93,.94,"#83a8a7")
    for i in range(17):
        a = .07 + i*(.625/17)
        yield rect("canopy frame", a,.07,a+.005,.695,.94,.96,ivory)
        yield rect("canopy frame", .07,a,.695,a+.005,.94,.96,ivory)
