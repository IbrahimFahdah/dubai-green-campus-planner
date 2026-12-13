"""Bridge screening in projected metres. No inferred doors or structural anchors."""
from math import hypot
from shapely.geometry import LineString, Point

TOL = .001


def end_cut(line, width, start):
    points = list(line.coords)
    if not start:
        points.reverse()
    x, y = points[0]
    a, b = next(p for p in points[1:] if p != points[0])
    dx, dy = a-x, b-y
    scale = width / (2*hypot(dx, dy))
    return LineString([(x-dy*s, y+dx*s) for s in (-scale, scale)])


def contact(cut, footprint):
    if footprint.exterior.buffer(TOL).covers(cut):
        return f"Full {cut.length:.2f} m end meets outline in plan."
    return "Center touches in plan. Full width does not align."


def floor_check(building, z):
    if z >= building.height:
        return "Deck at or above roof."
    pitch = building.height / building.floors
    index = min(range(building.floors), key=lambda i: abs(z-i*pitch))
    delta = z-index*pitch
    use = "parking" if index < building.parking_levels else "non-parking"
    match = "matches" if abs(delta) <= TOL else f"is {delta:+.3f} m from"
    return (f"With equal storeys, deck {match} floor {index+1} "
            f"({use}, {index*pitch:.2f} m).")


def review(edit, line, deck, building, footprint, target, frame, roads):
    z = edit.height
    result = {"Deck": f"{line.length:.2f} m long, level at proposed Z {z:.2f} m."}
    if building:
        cut = end_cut(line, edit.width, True)
        summary = contact(cut, footprint)
        if deck.intersection(footprint).area > .001:
            summary += " Deck overlaps footprint."
        result["Start"] = f"{building.label or building.id}. {summary} {floor_check(building,z)}"
    else:
        result["Start"] = "No proposed building at the start point."
    if target:
        name, outline = target
        cut = end_cut(line, edit.width, False)
        result["End"] = f"{name}. {contact(cut, outline)} Floor level unknown."
        if frame is not None:
            solid = any(low <= z <= high and shape.distance(Point(line.coords[-1])) <= TOL
                        for shape, low, high in frame)
            result["Facade"] = ("Deck center meets modeled solid stone frame." if solid else
                                "No modeled stone contact at deck center. No opening inferred.")
    else:
        result["End"] = "No HQ or Block B contact at the end point."
    for key, (road, meta) in roads.items():
        if meta["kind"] != "road" or not road.intersects(deck):
            continue
        hit = line.intersection(road)
        points = [p for p in getattr(hit, "geoms", [hit]) if p.geom_type == "Point"]
        stations = ", ".join(f"{s:.2f} m" for s in sorted(line.project(p) for p in points))
        result[f"{meta['name'] or 'Road'} · {key}"] = (
            "Centerlines overlap." if hit.length else
            f"Centerlines meet {stations} from start." if stations else
            "Deck intersects road centerline off axis.")
    result["Clearance"] = ("Unknown. Need road profile, width, required clearance and structural depth. "
                           "Deck Z is not clearance.")
    result["Access"] = ("Both ends need verified openings, landing space, step-free routes and security review. "
                        "Supports, attachments and permissions unverified.")
    return result
