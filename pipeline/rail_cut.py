"""A2: Polish rail GTFS (M. Kuranowski) cut to the model area and to one weekday, relabelled to the ZDiT model day.

Keeps only rail (route_type 2; replacement buses `*_BUS` are dropped), trips running on SRC_DAY, and stop_times inside
the network area polygon (trips with < 2 stops left are dropped; a trip leaving and re-entering the area gets a direct hop).
calendar_dates is rewritten to MODEL_DAY so that one `--date` serves both feeds in CreateTransitScheduleFromGtfs.
usage: uv run python pipeline/rail_cut.py <polish_trains.zip> <out.zip> [SRC_DAY=20261215] [MODEL_DAY=20261208]"""
import io, json, sys, zipfile
import pandas as pd, shapely
from shapely.geometry import shape
from shapely import wkt
from pyproj import Transformer

src, dst = sys.argv[1], sys.argv[2]
SRC_DAY = sys.argv[3] if len(sys.argv) > 3 else "20261215"
MODEL_DAY = sys.argv[4] if len(sys.argv) > 4 else "20261208"
area = wkt.load(open("scenarios/lodz/area/network_area.wkt", encoding="utf8"))  # EPSG:2180
z = zipfile.ZipFile(src)
rd = lambda n: pd.read_csv(z.open(n), dtype=str, keep_default_na=False)
routes, trips, st, stops, cd = rd("routes.txt"), rd("trips.txt"), rd("stop_times.txt"), rd("stops.txt"), rd("calendar_dates.txt")
cd = cd[cd.date == SRC_DAY]
on = set(cd.service_id[cd.exception_type == "1"]) - set(cd.service_id[cd.exception_type == "2"])
rail = set(routes.route_id[routes.route_type == "2"])
trips = trips[trips.route_id.isin(rail) & trips.service_id.isin(on)]
tf = Transformer.from_crs(4326, 2180, always_xy=True)
x, y = tf.transform(stops.stop_lon.astype(float).values, stops.stop_lat.astype(float).values)
stops["inside"] = shapely.contains_xy(area, x, y)
ins = set(stops.stop_id[stops.inside])
st = st[st.trip_id.isin(trips.trip_id) & st.stop_id.isin(ins)].copy()
st["stop_sequence"] = st.stop_sequence.astype(int)
st = st.sort_values(["trip_id", "stop_sequence"])
n = st.groupby("trip_id").size()
keep = set(n[n >= 2].index)
st = st[st.trip_id.isin(keep)]
trips = trips[trips.trip_id.isin(keep)]
stops = stops[stops.stop_id.isin(set(st.stop_id))]
routes = routes[routes.route_id.isin(set(trips.route_id))]
agencies = rd("agency.txt"); agencies = agencies[agencies.agency_id.isin(set(routes.agency_id))]
cal = pd.DataFrame({"service_id": sorted(set(trips.service_id)), "date": MODEL_DAY, "exception_type": "1"})
st = st.drop(columns=["shape_dist_traveled"], errors="ignore")
trips = trips.drop(columns=["shape_id"], errors="ignore")
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as o:
    for name, d in [("agency.txt", agencies), ("routes.txt", routes), ("trips.txt", trips), ("stop_times.txt", st),
                    ("stops.txt", stops.drop(columns=["inside"])), ("calendar_dates.txt", cal)]:
        b = io.StringIO(); d.to_csv(b, index=False, lineterminator="\n"); o.writestr(name, b.getvalue())
print(f"trips {len(trips)}  routes {len(routes)}  stops {len(stops)}  stop_times {len(st)}  agencies {sorted(agencies.agency_id)}")
print(trips.merge(routes[["route_id", "agency_id"]], on="route_id").groupby("agency_id").size().to_dict())
