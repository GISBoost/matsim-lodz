"""Bus passes per car link from the ZDiT timetable (przegląd 2026-12-15, ryzyko 3): GPR (kolumna `autobusy`) and SMH (CNOSSOS kat. 2 + 3)
count buses, while the model has no buses on the road network (PT runs on its own pseudo-links). The file is added to the model heavy class in
walidacja_lodz.py and used as the known part of the heavy target in background_od.py (bus=...).
Link = shape passes it: points at 25/50/75% of the link within TOL m of the shape and heading within ANG deg. Only route_type 3 (trams are not
counted by GPR/SMH). Day = service date of the static feed used by the model.
  uv run python -I pipeline/autobusy_linki.py <gtfs.zip> <YYYYMMDD> <out.csv>"""
import gzip, io, sys, zipfile
import numpy as np, pandas as pd
from lxml import etree
from pyproj import Transformer
from shapely import STRtree
from shapely.geometry import LineString, Point

TOL, ANG = 15.0, 35.0
gtfs, day, out = sys.argv[1:4]
z = zipfile.ZipFile(gtfs)
rd = lambda n, **k: pd.read_csv(io.BytesIO(z.read(n)), encoding="utf-8-sig", dtype=str, **k)
routes, trips, cal, cd = rd("routes.txt"), rd("trips.txt"), rd("calendar.txt"), rd("calendar_dates.txt")
wd = pd.Timestamp(day).day_name().lower()
act = set(cal[(cal[wd] == "1") & (cal.start_date <= day) & (cal.end_date >= day)].service_id)
act |= set(cd[(cd.date == day) & (cd.exception_type == "1")].service_id)
act -= set(cd[(cd.date == day) & (cd.exception_type == "2")].service_id)
bus = set(routes[routes.route_type == "3"].route_id)
t = trips[trips.service_id.isin(act) & trips.route_id.isin(bus)]
per_shape = t.groupby("shape_id").size()
sh = rd("shapes.txt", usecols=["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"])
sh = sh[sh.shape_id.isin(per_shape.index)].astype({"shape_pt_lat": float, "shape_pt_lon": float, "shape_pt_sequence": int}).sort_values(["shape_id", "shape_pt_sequence"])
tr = Transformer.from_crs(4326, 2180, always_xy=True)
sh["x"], sh["y"] = tr.transform(sh.shape_pt_lon.values, sh.shape_pt_lat.values)
ids, lines = [], []
for sid, g in sh.groupby("shape_id"):
    if len(g) > 1:
        ids.append(sid); lines.append(LineString(np.c_[g.x, g.y]))
tree = STRtree(lines)
print("bus trips", len(t), "shapes", len(lines), "of", len(per_shape))

with gzip.open("scenarios/lodz/network.xml.gz", "rb") as f:
    root = etree.parse(f).getroot()
nodes = {n.get("id"): (float(n.get("x")), float(n.get("y"))) for n in root.iter("node")}


def heading(a, b):
    return np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0]))


rows, bus_km = [], 0.0
for l in root.iter("link"):
    if "car" not in l.get("modes", "").split(","):
        continue
    a, b = nodes[l.get("from")], nodes[l.get("to")]
    geom = LineString([a, b])
    if geom.length < 1:
        continue
    pts = [geom.interpolate(f, normalized=True) for f in (.25, .5, .75)]
    h = heading(a, b); n = 0
    for i in tree.query(pts[1], predicate="dwithin", distance=TOL):
        s = lines[i]
        if any(s.distance(p) > TOL for p in pts):
            continue
        d = s.project(pts[1]); p0, p1 = s.interpolate(max(d - 5, 0)), s.interpolate(min(d + 5, s.length))
        if abs((heading((p0.x, p0.y), (p1.x, p1.y)) - h + 180) % 360 - 180) <= ANG:
            n += int(per_shape[ids[i]])
    if n:
        rows.append((l.get("id"), n)); bus_km += n * geom.length / 1000
r = pd.DataFrame(rows, columns=["link", "buses"])
r.to_csv(out, index=False, lineterminator="\n")
gt_km = sum(per_shape[s] * L.length / 1000 for s, L in zip(ids, lines))
print(f"links with buses {len(r)}, bus-km on links {bus_km:,.0f} of {gt_km:,.0f} in GTFS shapes ({bus_km / gt_km:.0%})")
