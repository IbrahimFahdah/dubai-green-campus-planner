"""Garden Court, a proposed layout relative to the mapped east lot in UTM 40N."""
from math import radians, cos, sin


def garden_court(site, reverse, block_b):
    # Align with the lot's long northern edge. Coordinates below are design
    # inputs in metres in this frame, never claims about existing features.
    origin = site.centroid
    a = radians(-23)

    def point(x, y):
        return reverse.transform(origin.x + x*cos(a) - y*sin(a),
                                 origin.y + x*sin(a) + y*cos(a))

    edits = []

    def add(key, name, kind, points, floors=1, height=4, width=2, parking_levels=0):
        edits.append(dict(id=key, label=name, kind=kind, points=[point(*p) for p in points],
                          floors=floors, height=height, width=width, parking_levels=parking_levels))

    add("offices", "Municipal offices", "building",
        [(-51,-5),(-31,-5),(-31,25),(-4,25),(-4,49),(-51,49)], 5, 20)
    add("civic", "Civic services", "building",
        [(4,25),(45,25),(45,-5),(65,-5),(65,49),(4,49)], 3, 12, parking_levels=1)
    add("exhibit", "Innovation pavilion", "building",
        [(-22,-11),(12,-11),(12,-29),(6,-35),(-22,-35)], 2, 8)

    add("spine", "Campus promenade", "path", [(-65,-8),(78,-8)], width=6)
    add("north", "North entrance", "path", [(0,57),(0,-5)], width=5)
    add("south", "Garden walk", "path", [(-26,-11),(-26,-40),(-34,-58)], width=4)
    add("east", "Pavilion walk", "path", [(16,-11),(16,-33),(26,-44)], width=4)

    add("west-court", "Quiet garden", "green",
        [(-28,-2),(-8,-2),(-5,1),(-5,22),(-28,22)])
    add("east-court", "Civic lawn", "green",
        [(5,1),(9,-2),(38,-2),(42,2),(42,22),(5,22)])
    add("grove", "West grove", "green",
        [(-63,-13),(-30,-13),(-30,-39),(-38,-56),(-78,-45),(-76,-38),(-67,-29)])
    add("oasis", "South garden", "green",
        [(-30,-59),(-23,-40),(-20,-38),(12,-38),(21,-48),(15,-56),(13,-63),(4,-68)])
    add("terrace", "East garden", "green",
        [(20,-13),(54,-13),(54,-23),(41,-21),(36,-41),(30,-45),(20,-32)])
    add("edge", "North planting", "green",
        [(-60,-2),(-55,53),(-5,53),(-5,55),(-56,55),(-63,1)])
    add("east-edge", "East planting", "green",
        [(68,-3),(77,-3),(74,13),(76,41),(70,52),(64,55),(5,55),(5,52),(63,52),(68,48)])

    add("west-pv", "West PV shade", "canopy", [(-50,-10.5),(-4,-10.5),(-4,-5.5),(-50,-5.5)])
    add("east-pv", "East PV shade", "canopy", [(4,-10.5),(64,-10.5),(64,-5.5),(4,-5.5)])
    add("north-pv", "North PV shade", "canopy", [(-2,0),(2,0),(2,48),(-2,48)])
    # Midpoint of the mapped street-facing segment of way 436235928.
    # Approach both facades normally so the entire flat ends meet in plan.
    from shapely.geometry import LineString
    edge = LineString(block_b.exterior.coords[3:5])
    landing = edge.interpolate(.5, normalized=True)
    def projected(x,y):
        return (origin.x + x*cos(a) - y*sin(a), origin.y + x*sin(a) + y*cos(a))
    wall = LineString([projected(-51,-5), projected(-51,49)])
    opposite = wall.interpolate(wall.project(landing))
    mid = LineString([opposite,landing]).interpolate(.5, normalized=True)
    start = wall.interpolate(wall.project(mid))
    end = edge.interpolate(edge.project(mid))
    edits.append(dict(id="link", label="Proposed Block B link", kind="bridge",
                      points=[reverse.transform(p.x,p.y) for p in (start,mid,end)],
                      floors=1, height=8, width=4))
    return dict(lot=680619106, edits=edits, levels=1, surface=0, per_level=None)
