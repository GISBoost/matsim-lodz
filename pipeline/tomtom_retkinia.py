"""D38f: which streets do routes from Retkinia use, TomTom (typical traffic) vs the model (a1d link times of the same hour)?
TomTom answers stay in process memory only (Kutno D22 variant A); the repo gets counts of routes per street and time ratios.
  uv run python -W ignore pipeline/tomtom_retkinia.py [--test]
Budget and log shared with tomtom_lodz.py (reports/tomtom_lodz/fetch_tomtom.tsv)."""
import json, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

import numpy as np
import osmium
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import tomtom_lodz as T

TEST = "--test" in ARGS
ORIG = {"zachod": (526350, 431250), "srodek": (527150, 431450), "wschod": (527950, 431850)}   # Retkinia, EPSG:2180, housing blocks
DEST = {"centrum": (531650, 434950), "manufaktura": (530650, 434850), "poludnie_rzgowska": (533300, 425800), "widzew": (537000, 430300),
        "teofilow": (526700, 437300), "pabianice": (521300, 421800)}
WHEN = {"rano": 7, "poludnie": 12}
STREETS = ["Bandurskiego", "Włókniarzy", "Mickiewicza", "Wyszyńskiego", "Waltera-Janke", "Krakowska", "Popiełuszki", "Kusocińskiego",
           "Retkińska", "Maratońska", "Konstantynowska", "Pabianicka", "Jana Pawła II", "Krzemieniecka", "Obywatelska", "Kraszewskiego"]

L, xy = T.network()
idx = pd.Series(np.arange(len(L)), L.id)
z = np.load(T.WORK / "a1d.npz"); ts, tn = z["ts"], z["tn"]
free = L.free_s.to_numpy()
want = set(L.origid[L.type.str.match("(primary|secondary|tertiary|trunk)") & (L.origid != "")].astype("int64"))
names = {}


class H(osmium.SimpleHandler):
    def way(self, w):
        if w.id in want:
            names[w.id] = w.tags.get("name", "")


H().apply_file("data/raw/osm/lodzkie-261015.osm.pbf")
lname = L.origid.map(lambda o: names.get(int(o), "") if o else "").to_numpy()
lstreet = np.array([next((s for s in STREETS if s in n), "") for n in lname])

tree = cKDTree(xy)


MIN_M = 300   # a route uses a street when it drives at least 300 m on it


def model_route(o, d, h):
    sec = np.where(tn[:, h] > 0, ts[:, h] / np.maximum(tn[:, h], 1), free)
    G, uv = T.graph_times(L, xy, sec + L.length.to_numpy() / 1000 * 27)   # berlin7 distance cost (ERRORS 32)
    a, b = tree.query(o)[1], tree.query(d)[1]
    dist, pred = dijkstra(G, indices=[a], return_predecessors=True)
    m, n, t, path = {}, b, 0.0, [b]
    while n != a and n >= 0:
        p = pred[0, n]; li = uv[(p, n)]; m[lstreet[li]] = m.get(lstreet[li], 0) + L.length.iat[li]; t += sec[li]; n = p; path.append(n)
    return {k for k, v in m.items() if k and v >= MIN_M}, t, xy[path[::-1]]


MIDS = np.c_[(xy[L.u, 0] + xy[L.v, 0]) / 2, (xy[L.u, 1] + xy[L.v, 1]) / 2]


def tomtom_streets(pts):
    """streets with >= MIN_M of network links (one direction counted once per OSM way side) within 15 m of the densified TomTom polyline"""
    seg = [np.linspace(pts[i], pts[i + 1], max(2, int(np.hypot(*(pts[i + 1] - pts[i])) // 5) + 1)) for i in range(len(pts) - 1)]
    dense = np.vstack(seg)
    k = lstreet != ""
    d, _ = cKDTree(dense).query(MIDS[k])
    near = pd.Series(np.where(d < 15, L.length.to_numpy()[k], 0)).groupby(lstreet[k]).sum() / 2   # both directions of a two-way street lie near the line
    return set(near[near >= MIN_M].index)


R = [(on, dn, w) for on in ORIG for dn in DEST for w in WHEN]
if "--selftest" in ARGS:   # the model route itself as the "TomTom" line: street sets must agree
    ok = [model_route(ORIG[on], DEST[dn], WHEN[w]) for on, dn, w in R]
    j = [len(s_ & tomtom_streets(g)) / max(len(s_ | tomtom_streets(g)), 1) for s_, _, g in ok]
    print("selftest Jaccard mean", round(float(np.mean(j)), 3), "min", round(float(np.min(j)), 3)); sys.exit()
if TEST:
    R = R[:1]
today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
print(f"requests {len(R)}; Lodz so far {T.used_lodz()}/{T.BUDGET}; key today UTC {T.used(today)}/{T.BUDGET_DAY}")
if T.used_lodz() + len(R) > T.BUDGET or T.used(today) + len(R) > T.BUDGET_DAY:
    sys.exit("budget exceeded, stop")
key = T.api_key()
assert key, "no TOMTOM_API_KEY"
rows, n = [], T.used_lodz()
with (T.OUT / "fetch_tomtom.tsv").open("a", encoding="utf-8") as log:
    for on, dn, w in R:
        (olon, olat), (dlon, dlat) = T.TO_WGS.transform(*ORIG[on]), T.TO_WGS.transform(*DEST[dn])
        ep = f"https://api.tomtom.com/routing/1/calculateRoute/{olat:.6f},{olon:.6f}:{dlat:.6f},{dlon:.6f}/json"
        p = dict(departAt=f"{T.DAY}T{WHEN[w]:02d}:30:00{T.TZ}", traffic="true", routeType="fastest", travelMode="car", computeTravelTimeFor="all")
        url, masked = ep + "?" + urllib.parse.urlencode({**p, "key": key}), ep + "?" + urllib.parse.urlencode({**p, "key": "***"})
        t0 = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                code, body = resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            code, body = e.code, ""
        n += 1
        assert key not in masked
        log.write(f"{t0}\t{code}\t{n}\tretkinia\t{masked}\n"); log.flush()
        if code in (401, 403):
            sys.exit(f"HTTP {code}")
        if code != 200:
            continue
        r = json.loads(body)["routes"][0]
        pts = [(q["longitude"], q["latitude"]) for leg in r["legs"] for q in leg["points"]]
        px, py = T.TO_PL.transform(*np.array(pts).T)
        tt_s = tomtom_streets(np.c_[px, py])
        mm_s, mt, _ = model_route(ORIG[on], DEST[dn], WHEN[w])
        rows.append(dict(o=on, d=dn, w=w, tt=tt_s, mm=mm_s, t_tt=r["summary"]["historicTrafficTravelTimeInSeconds"], t_mm=mt,
                         len_tt=r["summary"]["lengthInMeters"]))
        time.sleep(1 / T.QPS)

# aggregates only (variant A): per street, number of routes using it; time ratio model / TomTom
agg = {s: dict(tomtom=sum(s in r["tt"] for r in rows), model=sum(s in r["mm"] for r in rows), oba=sum(s in r["tt"] and s in r["mm"] for r in rows)) for s in STREETS}
ratio = pd.Series([r["t_mm"] / r["t_tt"] for r in rows])
rep = dict(trasy=len(rows), zapytania=len(R), test=TEST, model="a1d, czasy linków tej samej godziny + koszt odległości berlin7",
           ulice={k: v for k, v in agg.items() if v["tomtom"] or v["model"]},
           czas_model_do_tomtom={w: round(float(pd.Series([r["t_mm"] / r["t_tt"] for r in rows if r["w"] == w]).median()), 3) for w in WHEN} if rows else None,
           zgodnosc_zbioru_ulic=round(float(np.mean([len(r["tt"] & r["mm"]) / max(len(r["tt"] | r["mm"]), 1) for r in rows])), 3) if rows else None)
(T.OUT / ("retkinia_test.json" if TEST else "retkinia.json")).write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(rep, indent=1, ensure_ascii=False))
