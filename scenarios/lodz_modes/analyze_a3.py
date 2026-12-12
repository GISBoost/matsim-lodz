"""A3 analysis of a modes run. usage: analyze_a3.py <output_dir> <transitVehicles.xml.gz> <sample=0.1> <out.json>
- modestats of the last 10 iterations (max change in pp per mode)
- residents (person id 'dp*') trip shares by main mode: all, by end activity, by euclidean distance band
- tours (home to home) of the final selected plans: car or bike mixed with another mode (should be 0), car legs of carAvail=never
- boardings x 1/sample, transit vehicle load (max occupancy x 1/sample vs seats+standing), stuckAndAbort"""
import collections, gzip, io, json, os, sys
import numpy as np, pandas as pd, zstandard
from lxml import etree

d, tv, sample, outp = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
res = {}
zr = lambda p: zstandard.ZstdDecompressor().stream_reader(open(p, "rb"))
ms = pd.read_csv(f"{d}/modestats.csv", sep=";").set_index("iteration")
last = ms.tail(10) * 100
res["modestats_last10_pp_max_change"] = {m: round(float(last[m].max() - last[m].min()), 2) for m in ms.columns}
res["modestats_last_iter_all_agents_pct"] = {m: round(float(ms.iloc[-1][m] * 100), 2) for m in ms.columns}
tr = pd.read_csv(io.BytesIO(zr(f"{d}/output_trips.csv.zst").read()), sep=";", low_memory=False)
r = tr[tr.person.astype(str).str.startswith("dp")].copy()
pct = lambda s: {k: round(float(v) * 100, 2) for k, v in s.value_counts(normalize=True).items()}
res["residents_trips"] = int(len(r)); res["residents_modes_pct"] = pct(r.main_mode)
res["residents_by_end_activity_pct"] = {a: pct(g.main_mode) | {"n": int(len(g))} for a, g in r.groupby("end_activity_type") if len(g) >= 30}
r["band"] = pd.cut(r.euclidean_distance / 1000, [0, 1, 2, 5, 10, 20, 1e9], labels=["<1", "1-2", "2-5", "5-10", "10-20", ">20"])
res["residents_by_distance_km_pct"] = {str(b): pct(g.main_mode) | {"n": int(len(g))} for b, g in r.groupby("band", observed=True)}
# plans
bad = collections.Counter(); never_car = 0
with zr(f"{d}/output_plans.xml.zst") as f:
    for _, p in etree.iterparse(f, tag="person"):
        at = {a.get("name"): a.text for a in p.iter("attribute")}
        sel = [x for x in p.findall("plan") if x.get("selected") == "yes"][0]
        tour = []; tours = []
        for el in sel:
            if el.tag == "leg": tour.append(el.get("mode"))
            elif el.tag == "activity" and el.get("type") == "home" and tour: tours.append(tour); tour = []
        if tour: tours.append(tour)
        for t in tours:
            s = set(t)
            if len(s) > 1 and ({"car", "bike"} & s): bad["tours_mixed_car_or_bike"] += 1
        bad["tours"] += len(tours)
        if at.get("carAvail") == "never": never_car += sum(m == "car" for t in tours for m in t)
        p.clear()
res["tours"] = dict(bad); res["car_legs_never"] = never_car
# vehicle capacity
cap = {}; vt = {}
with gzip.open(tv, "rb") as f:
    for _, e in etree.iterparse(f):
        tag = etree.QName(e).localname
        if tag == "vehicleType":
            c = [x for x in e if etree.QName(x).localname == "capacity"][0]
            vt[e.get("id")] = int(c.get("seats")) + int(c.get("standingRoomInPersons"))
        elif tag == "vehicle": cap[e.get("id")] = vt[e.get("type")]
occ = collections.Counter(); mx = collections.Counter(); board = 0; stuck = 0; stuck_modes = collections.Counter()
with zr(f"{d}/output_events.xml.zst") as f:
    for _, el in etree.iterparse(f, tag="event"):
        t = el.get("type")
        if t == "PersonEntersPtVehicle":
            v = el.get("vehicle"); occ[v] += 1; board += 1; mx[v] = max(mx[v], occ[v])
        elif t == "PersonLeavesPtVehicle": occ[el.get("vehicle")] -= 1
        elif t == "stuckAndAbort": stuck += 1; stuck_modes[el.get("legMode")] += 1
        el.clear()
res["boardings_sample"] = board; res["boardings_scaled"] = round(board / sample)
ratio = np.array([mx[v] / sample / cap[v] for v in mx if v in cap])
res["pt_vehicle_load"] = dict(vehicles_with_passengers=int(len(ratio)), vehicles_total=len(cap), median_max_load_vs_capacity=round(float(np.median(ratio)), 3),
    p95=round(float(np.quantile(ratio, .95)), 3), max=round(float(ratio.max()), 3), vehicles_over_capacity=int((ratio > 1).sum()), over_80pct=int((ratio > .8).sum()))
res["stuckAndAbort"] = stuck; res["stuck_leg_modes"] = dict(stuck_modes)
json.dump(res, open(outp, "w"), indent=1, ensure_ascii=False); print(json.dumps(res, indent=1, ensure_ascii=False))
