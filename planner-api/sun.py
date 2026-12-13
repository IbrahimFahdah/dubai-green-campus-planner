"""Dubai TMYx screening. Local standard time, horizontal receivers."""
import csv
from datetime import date, timedelta
from functools import lru_cache
from hashlib import sha256
from math import sin, cos, pi, asin, degrees, radians
from pathlib import Path
from zipfile import ZipFile
from shapely import union_all
from shapely.affinity import translate
from shapely.geometry import Polygon

SOURCE = "https://climate.onebuilding.org/WMO_Region_2_Asia/ARE_United_Arab_Emirates/ARE_DU_Dubai.Intl.AP.411940_TMYx.2009-2023.zip"
HASH = "2222a4876bed22c24122ebb8e0a9578aa2ca62cd11766da5ff4e758d5c49a869"

@lru_cache
def weather():
    file = Path(__file__).resolve().parents[1]/"data/dubai-tmyx.zip"
    if not file.exists() or sha256(file.read_bytes()).hexdigest()!=HASH:
        raise ValueError("Missing or changed Dubai TMYx archive")
    with ZipFile(file) as archive:
        rows = archive.read(next(n for n in archive.namelist() if n.endswith(".epw")))
    hours = []
    monthly = [0]*12
    for r in csv.reader(rows.decode("latin1").splitlines()[8:]):
        dt = date(2025,1,1)+timedelta(days=len(hours)//24)
        h = len(hours)%24
        if (int(r[1]),int(r[2]),int(r[3])) != (dt.month,dt.day,h+1):
            raise ValueError("Unexpected EPW chronology")
        t,rh,ghi,wind = (float(r[i]) for i in (6,8,13,21))
        if not (-60<t<70 and 0<=rh<=100 and 0<=ghi<9999 and 0<=wind<999):
            raise ValueError("Invalid EPW reading")
        monthly[dt.month-1] += int(8<=h<18 and 18<=t<=30 and rh<=70 and wind<=6)
        hours.append((t,rh,ghi,wind))
    if len(hours)!=8760:
        raise ValueError("Incomplete weather year")
    return hours, monthly, sum(r[2] for r in hours)/1000

def direction(day, hour):
    # NOAA fractional-year approximation at the midpoint of the EPW interval.
    a = 2*pi/365*(day-1+(hour+.5-12)/24)
    eq = 229.18*(.000075+.001868*cos(a)-.032077*sin(a)-.014615*cos(2*a)-.040849*sin(2*a))
    d = (.006918-.399912*cos(a)+.070257*sin(a)-.006758*cos(2*a)
         +.000907*sin(2*a)-.002697*cos(3*a)+.00148*sin(3*a))
    lat = radians(25.2644)
    h = radians(15*(hour+.5-12)+55.3125-60+eq/4)
    return (-cos(d)*sin(h), cos(lat)*sin(d)-sin(lat)*cos(d)*cos(h),
            sin(lat)*sin(d)+cos(lat)*cos(d)*cos(h))

def screening(plan, parts, walks, gardens, context):
    hours,monthly,annual = weather()
    day,h = plan.day, plan.hour
    t,rh,ghi,wind = hours[(day-1)*24+h]
    x,y,z = direction(day,h)
    area = sum(Polygon(p["ring"]).area for p in parts if p["kind"]=="module")
    metrics = dict(temperature=t,humidity=rh,wind=wind,ghi=ghi,monthly=monthly,
                   annual_ghi=round(annual,2),pv_area=round(area,2),
                   pv_kwh=round(annual*area*.20*.8),altitude=round(degrees(asin(z)),1),
                   sun=[round(i,7) for i in (x,y,z)],paths=None,gardens=None)
    if z<=0:
        return metrics, []
    casts = []
    for g,lo,hi in context + [(Polygon(p["ring"]),p["low"],p["high"]) for p in parts
                               if p["kind"] in ("roof","lid","crown","shade","awning")]:
        def project(v):
            return translate(g,-x*v/z,-y*v/z)
        upper = project(hi)
        if lo==hi or hi-lo<.4:
            casts.append(upper)
        else:
            lower = project(lo)
            casts.extend([lower,upper])
            for a,b,c,d in zip(lower.exterior.coords, list(lower.exterior.coords)[1:],
                               upper.exterior.coords,list(upper.exterior.coords)[1:]):
                casts.append(Polygon([a,b,d,c]).convex_hull)
    shade = union_all(casts)
    overlays = []
    for name, zones in (("paths",walks),("gardens",gardens)):
        if not zones:
            continue
        region = union_all(zones)
        covered = region.intersection(shade)
        metrics[name] = round(100*covered.area/region.area,1)
        for poly in getattr(covered,"geoms",[covered]):
            if poly.geom_type=="Polygon" and poly.area>.001:
                overlays.append([list(r.coords) for r in [poly.exterior,*poly.interiors]])
    return metrics, overlays

def climate(metrics):
    rows = []
    def add(name,value,unit,method):
        if value is not None:
            rows.append(dict(name=name,value=value,unit=unit,method=method,source_id="tmyx",assumed=True))
    for key,unit in (("temperature","°C"),("humidity","%"),("wind","m/s"),("ghi","Wh/m²"),
                     ("annual_ghi","kWh/m²/year")):
        add(key,metrics[key],unit,"Dubai Airport TMYx 2009–2023, local standard time")
    for i,value in enumerate(metrics["monthly"],1):
        add(f"potential_shaded_hours_{i}",value,"h","08–18 GST, 18–30 °C, RH ≤70%, wind ≤6 m/s")
    for key in ("paths","gardens"):
        add(key,metrics[key],"%","Ground shadow area at interval midpoint / proposed zone area")
    add("pv_area",metrics["pv_area"],"m²","Fitted horizontal modules")
    add("pv_kwh",metrics["pv_kwh"],"kWh/year","Annual GHI × module area × 20% × 0.80")
    add("altitude",metrics["altitude"],"degrees","Fractional year solar approximation")
    return dict(status="screening",weather_source_id="tmyx",results=rows,limitations=[
        "Airport typical year. Shaded-hour filter excludes radiant load and local airflow. No comfort guarantee.",
        "Opaque massing and crowns. Unknown neighbor heights omitted. PV excludes local shading."])
