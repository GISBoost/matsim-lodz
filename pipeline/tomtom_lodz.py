"""Travel times and free-flow speeds of the Lodz model vs TomTom (docs/projekt/plan_tomtom.md). Validation, not calibration.

Commands (uv run python -W ignore pipeline/tomtom_lodz.py <cmd>):
  sample      pairs (resident car trips 3-12 km in Lodz), corridors (8 radials to the centre), segments (link midpoints, groups E/F/A/B)
              and the analysis/validation split -> OUT/sample.csv (model geometry only, no TomTom data)
  model       hourly link times from events of the runs in RUNS -> WORK/<run>.npz; city congestion level (T0) -> OUT/t0_congestion.json
  selftest    the metrics fed with fake TomTom answers built from the model itself (ratios must be 1)
  fetch [--test] [--routes]   (--routes: pairs and corridors only, 263 requests, for new model variants)
              requests to TomTom, answers ONLY in process memory (Kutno D22 variant A: TomTom terms 11.4, 11.6.1, 11.6.10);
              metrics -> OUT/metrics.json, aggregated chart OUT/tomtom.png; per-object chart only in WORK (gitignored).
Budget: BUDGET requests for Lodz (log OUT/fetch_tomtom.tsv: UTC time, HTTP code, counter, batch, URL with key ***; no answers);
daily limit of the shared key counted over this log and the Kutno log. Key: TOMTOM_API_KEY, .env, or ../matsim-kutno/.env.
"""
import gzip, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
import zstandard
from lxml import etree
from pyproj import Transformer
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

OUT, WORK = Path("reports/tomtom_lodz"), Path("output/tomtom")
KUTNO_LOG = Path("../matsim-kutno/reports/etap2/g5_czasy_tomtom/fetch_tomtom.log")
RUNS = {"C4b": ["output/c4r_c4b/a5-run-s4711/asc_S2_confirm_s4711", "output/c4r_c4b/a5-run-s1/asc_S2_confirm_s1"],
        "N1": ["output/lodz_10pct_l8_N1_s4711", "output/lodz_10pct_l8_N1_s1"],
        "a1d": ["output/a1d_run/a5-run-s4711/asc_S2_confirm_s4711", "output/a1d_run/a5-run-s1/asc_S2_confirm_s1"],
        "a1e": ["output/a1e_run/a5-run-s4711/asc_S2_confirm_s4711", "output/a1e_run/a5-run-s1/asc_S2_confirm_s1"]}
RUNS = {k: v for k, v in RUNS.items() if all(Path(d, "output_events.xml.zst").exists() for d in v)}   # variants not downloaded yet are skipped
DAY, TZ = "2027-01-12", "+01:00"   # a working Tuesday after the holidays; future departAt = typical profile (Kutno D22 probe)
WINDOWS = {"rano": 7, "poludnie": 12, "popoludnie": 16}   # query at hh:30 (16:00 for the afternoon), model hour bin hh
WHEN = {"rano": "07:30", "poludnie": "12:30", "popoludnie": "16:00"}
CORR_H = list(range(6, 22))
CENTRE = (19.4560, 51.7770)       # Plac Wolnosci, Lodz
BUDGET, BUDGET_DAY, QPS = 800, 2300, 5
MIN_N = 5   # smallest group of TomTom objects reported in the repo
TO_WGS = Transformer.from_crs(2180, 4326, always_xy=True)
TO_PL = Transformer.from_crs(4326, 2180, always_xy=True)
LIGHT = lambda v: not v.startswith(("h", "pt_"))


def network():
    nodes, links = {}, []
    for _, e in etree.iterparse(gzip.open("scenarios/lodz/network.xml.gz"), events=("end",), tag=("node", "link")):
        if e.tag == "node":
            nodes[e.get("id")] = (float(e.get("x")), float(e.get("y")))
        else:
            a = {x.get("name"): x.text for x in e.iter("attribute")}
            links.append((e.get("id"), e.get("from"), e.get("to"), float(e.get("length")), float(e.get("freespeed")), a.get("speed_group", ""), a.get("type", ""),
                          float(a.get("allowed_speed", "nan")), a.get("origid", "")))
        e.clear()
    L = pd.DataFrame(links, columns=["id", "fr", "to", "length", "fs", "group", "type", "allowed", "origid"])
    nid = {n: i for i, n in enumerate(nodes)}
    L["u"], L["v"] = L.fr.map(nid), L.to.map(nid)
    xy = np.array(list(nodes.values()))
    L["free_s"] = np.floor(L.length / L.fs) + 1          # MATSim QSim: floor(length / freespeed) + 1 s
    return L, xy


def city():
    g = json.loads(Path("scenarios/lodz/area/gmina.geojson").read_text(encoding="utf-8"))["features"][0]["geometry"]
    return shapely.geometry.shape(g)


def link_hours(run_dir, L):
    """Mean traversal time per link and entry hour (light vehicles), and the T0 sums. Entry dropped on 'vehicle leaves traffic'."""
    idx = pd.Series(np.arange(len(L)), L.id)
    tsum, tn = np.zeros((len(L), 30)), np.zeros((len(L), 30))
    ent = {}
    pe = re.compile(r'time="([\d.]+)" type="(entered link|left link|vehicle leaves traffic)"[^>]* link="([^"]+)" vehicle="([^"]+)"')
    with zstandard.ZstdDecompressor().stream_reader(open(Path(run_dir) / "output_events.xml.zst", "rb")) as f:
        for line in io.TextIOWrapper(f, encoding="utf-8"):
            if 'link="' not in line or (m := pe.search(line)) is None or not LIGHT(m[4]):
                continue
            t, typ, k = float(m[1]), m[2], (m[3], m[4])
            if typ == "entered link":
                ent[k] = t
            elif typ == "left link":
                if (t0 := ent.pop(k, None)) is not None and (i := idx.get(m[3])) is not None:
                    h = min(int(t0 // 3600), 29)
                    tsum[i, h] += t - t0; tn[i, h] += 1
            else:
                ent.pop(k, None)
    return tsum, tn


def graph_times(L, xy, sec):
    """Shortest paths with link costs sec (s). Parallel links: cheapest kept."""
    d = pd.DataFrame(dict(u=L.u, v=L.v, w=sec, i=np.arange(len(L)))).sort_values("w").drop_duplicates(["u", "v"])
    G = csr_matrix((d.w.to_numpy() + 1e-6, (d.u.to_numpy(), d.v.to_numpy())), shape=(len(xy), len(xy)))
    return G, {(u, v): i for u, v, i in zip(d.u, d.v, d.i)}


def route(G, uv, L, sec, o, ds):
    """Times and lengths of shortest paths o -> each d (node indices)."""
    dist, pred = dijkstra(G, indices=o, return_predecessors=True)
    out = []
    for d in ds:
        n, length = d, 0.0
        while n != o and n >= 0:
            p = pred[n]
            if p < 0:
                break
            length += L.length.iat[uv[(p, n)]]; n = p
        out.append((float(dist[d]), length if n == o else np.nan))
    return out


def snapper(L, xy, ok):
    nodes = np.unique(np.r_[L.u[ok], L.v[ok]])
    tree = cKDTree(xy[nodes])
    return lambda x, y: int(nodes[tree.query([x, y])[1]])


# ---------------------------------------------------------------------------------------------------------------------
def cmd_sample():
    L, xy = network()
    C = city()
    rng = np.random.default_rng(4711)
    rows = []
    # pairs: resident car trips, both ends in Lodz, beeline 3-12 km (TAG M3.1 4.3.3: routes 3-15 km)
    t = pd.read_csv(Path(RUNS["C4b"][0]) / "output_trips.csv.zst", sep=";", usecols=["person", "main_mode", "start_x", "start_y", "end_x", "end_y", "euclidean_distance"])
    t = t[t.person.str.startswith("dp") & (t.main_mode == "car") & t.euclidean_distance.between(3000, 12000)]
    t = t[shapely.contains_xy(C, t.start_x, t.start_y) & shapely.contains_xy(C, t.end_x, t.end_y)]
    t = t.iloc[rng.choice(len(t), 45, replace=False)]
    sets = np.r_[["analiza"] * 30, ["walidacja"] * 15]; rng.shuffle(sets)
    for k, (r, s) in enumerate(zip(t.itertuples(), sets)):
        rows.append(dict(id=f"p{k:02d}", kind="para", set=s, ox=r.start_x, oy=r.start_y, dx=r.end_x, dy=r.end_y))
    # corridors: 8 points 7 km from the centre on primary/secondary/trunk links, inbound
    cx, cy = TO_PL.transform(*CENTRE)
    main = L.type.isin(["primary", "secondary", "trunk"]).to_numpy()
    snap_main = snapper(L, xy, main)
    for k, b in enumerate(range(0, 360, 45)):
        n = snap_main(cx + 7000 * np.sin(np.radians(b)), cy + 7000 * np.cos(np.radians(b)))
        rows.append(dict(id=f"k{b:03d}", kind="korytarz", set="profil", ox=xy[n, 0], oy=xy[n, 1], dx=cx, dy=cy))
    # segments: link midpoints, one direction per OSM way, inside Lodz (E, F) or in the model area (A, B)
    L["mx"], L["my"] = (xy[L.u, 0] + xy[L.v, 0]) / 2, (xy[L.u, 1] + xy[L.v, 1]) / 2
    for g, n, minlen in (("E", 60, 200), ("F", 60, 120), ("A", 8, 400), ("B", 12, 300)):
        c = L[(L.group == g) & (L.length >= minlen)].drop_duplicates("origid")
        if g in ("E", "F"):
            c = c[shapely.contains_xy(C, c.mx, c.my)]
        c = c.iloc[rng.choice(len(c), min(n, len(c)), replace=False)]
        s = np.where(np.arange(len(c)) % 3 == 2, "walidacja", "analiza")
        for r, ss in zip(c.itertuples(), s):
            rows.append(dict(id=f"s{g}{r.Index}", kind="segment", set=ss, link=r.id, group=g, ox=r.mx, oy=r.my))
    S = pd.DataFrame(rows)
    S["olon"], S["olat"] = TO_WGS.transform(S.ox.to_numpy(), S.oy.to_numpy())
    m = S.dx.notna()
    S.loc[m, "dlon"], S.loc[m, "dlat"] = TO_WGS.transform(S.dx[m].to_numpy(), S.dy[m].to_numpy())
    OUT.mkdir(parents=True, exist_ok=True)
    S.round(6).to_csv(OUT / "sample.csv", index=False, lineterminator="\n")
    print(S.groupby(["kind", "set"]).size().to_string())


def cmd_model():
    L, xy = network()
    C = city()
    inc = shapely.contains_xy(C, xy[L.u, 0], xy[L.u, 1])
    WORK.mkdir(parents=True, exist_ok=True)
    t0 = {}
    for tag, dirs in RUNS.items():
        if (WORK / f"{tag}.npz").exists() and "--force" not in sys.argv:   # link times of a run do not change
            z = np.load(WORK / f"{tag}.npz"); ts, tn = z["ts"], z["tn"]
        else:
            ts, tn = np.zeros((len(L), 30)), np.zeros((len(L), 30))
            for d in dirs:
                a, b = link_hours(d, L); ts += a; tn += b
                print(tag, d, "traversals", int(b.sum()), flush=True)
            np.savez_compressed(WORK / f"{tag}.npz", ts=ts, tn=tn)
        free = L.free_s.to_numpy()[:, None] * tn
        h = lambda sl: float(ts[inc, sl].sum() / free[inc, sl].sum() - 1)
        t0[tag] = dict(doba=round(h(slice(0, 30)), 3), szczyt_7_9=round(h(slice(7, 9)), 3), szczyt_15_18=round(h(slice(15, 18)), 3),
                       noc_0_5=round(h(slice(0, 5)), 3), po_godzinach={str(k): round(h(slice(k, k + 1)), 3) for k in range(5, 23)})
    t0["uwaga"] = ("Poziom zatłoczenia = czas jazdy / czas swobodny - 1, ważone przejazdami linków w granicach Łodzi (pojazdy lekkie modelu, dzień roboczy). "
                   "TomTom Traffic Index 2025 Łódź: 72,8% (średnia roczna wszystkich dni i godzin, inna definicja czasu swobodnego).")
    (OUT / "t0_congestion.json").write_text(json.dumps(t0, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in t0.items() if k != "uwaga"}, indent=1))


def model_side(L, xy, S):
    """Model times for every sample row and run: free-flow, windows, corridor hours; segment free speed."""
    snap = snapper(L, xy, ~L.type.str.startswith("motorway").to_numpy())
    free = L.free_s.to_numpy()
    res = {}
    for tag in RUNS:
        z = np.load(WORK / f"{tag}.npz")
        mean = np.where(z["tn"] > 0, z["ts"] / np.maximum(z["tn"], 1), free[:, None])
        mean = np.maximum(mean, free[:, None])
        hours = {"free": free, **{w: mean[:, h] for w, h in WINDOWS.items()}, **{f"h{h}": mean[:, h] for h in CORR_H}}
        R = {}
        od = S[S.kind != "segment"]
        o_n = [snap(x, y) for x, y in zip(od.ox, od.oy)]; d_n = [snap(x, y) for x, y in zip(od.dx, od.dy)]
        for key, sec in hours.items():
            if key.startswith("h") and key != "free":
                rows = od.kind.eq("korytarz").to_numpy()
            else:
                rows = od.kind.eq("para").to_numpy() if key != "free" else np.ones(len(od), bool)
            G, uv = graph_times(L, xy, sec)
            for i in np.flatnonzero(rows):
                R[(od.id.iat[i], key)] = route(G, uv, L, sec, o_n[i], [d_n[i]])[0]
        res[tag] = R
    seg = S[S.kind == "segment"].merge(L[["id", "fs", "allowed", "group"]].rename(columns={"id": "link", "group": "g"}), on="link")
    return res, seg


def metrics(m, o):
    m, o = np.asarray(m, float), np.asarray(o, float)
    k = np.isfinite(m) & np.isfinite(o) & (o > 0)
    m, o = m[k], o[k]
    if not len(o):
        return dict(n=0)
    e = m - o
    return dict(n=int(len(o)), iloraz_mediana=round(float(np.median(m / o)), 3), mape=round(float(np.mean(np.abs(e) / o) * 100), 1),
                pct_rmse_fhwa=round(float(np.sqrt(np.mean(e ** 2)) / np.mean(o) * 100), 1),
                tag_15pct_lub_60s=round(float(np.mean((np.abs(e) <= 0.15 * o) | (np.abs(e) <= 60)) * 100), 1))


def compare(S, res, seg, tt_route, tt_flow, L):
    """tt_route[(id, key)] = dict(t, t_free, length); tt_flow[id] = dict(ffs, coords) or None. Returns aggregates only."""
    rep = dict(dzien=DAY, okna=WHEN, pary={}, korytarze={}, segmenty={})
    pairs = S[S.kind == "para"]
    for tag, R in res.items():
        rep["pary"][tag] = {}
        for st in ("analiza", "walidacja"):
            p = pairs[pairs.set == st]
            r = {"swobodny": metrics([R[(i, "free")][0] for i in p.id], [tt_route.get((i, "rano"), {}).get("t_free", np.nan) for i in p.id])}
            for w in WINDOWS:
                r[w] = metrics([R[(i, w)][0] for i in p.id], [tt_route.get((i, w), {}).get("t", np.nan) for i in p.id])
            r["dlugosc_trasy"] = metrics([R[(i, "free")][1] for i in p.id], [tt_route.get((i, "rano"), {}).get("length", np.nan) for i in p.id])
            rep["pary"][tag][st] = r
        k = S[S.kind == "korytarz"]
        mod = np.array([[R[(i, f"h{h}")][0] for h in CORR_H] for i in k.id])
        rep["korytarze"][tag] = [round(float(x), 3) for x in np.median(mod / mod.min(axis=1, keepdims=True), axis=0)]
    k = S[S.kind == "korytarz"]
    tt = np.array([[tt_route.get((i, f"h{h}"), {}).get("t", np.nan) for h in CORR_H] for i in k.id])
    ttf = np.array([tt_route.get((i, "h6"), {}).get("t_free", np.nan) for i in k.id])
    rep["korytarze"]["TomTom"] = [round(float(x), 3) for x in np.nanmedian(tt / np.nanmin(tt, axis=1, keepdims=True), axis=0)]
    rep["korytarze"]["TomTom_do_swobodnego"] = [round(float(x), 3) for x in np.nanmedian(tt / ttf[:, None], axis=0)]
    rep["korytarze"]["godziny"] = CORR_H
    rep["korytarze"]["n"] = int(np.isfinite(tt).all(axis=1).sum())
    # segments: accept when the returned TomTom segment passes within 20 m of the link midpoint and runs parallel (30 deg)
    acc = []
    for r in seg.itertuples():
        f = tt_flow.get(r.id)
        if not f or not f.get("coords") or len(f["coords"]) < 2:
            continue
        x, y = TO_PL.transform(*np.array(f["coords"]).T)
        line = shapely.LineString(np.c_[x, y]); p = shapely.Point(r.ox, r.oy)
        if line.distance(p) > 20:
            continue
        s = line.project(p); a, b = line.interpolate(max(s - 15, 0)), line.interpolate(min(s + 15, line.length))
        lk = L.loc[L.id == r.link].iloc[0]
        bt = np.degrees(np.arctan2(b.x - a.x, b.y - a.y)); bl = np.degrees(np.arctan2(lk.v_x - lk.u_x, lk.v_y - lk.u_y))
        if abs((bt - bl + 90) % 180 - 90) > 30:
            continue
        acc.append(dict(set=r.set, g=r.g, model_kmh=r.fs * 3.6, tt_kmh=f["ffs"], limit_kmh=r.allowed * 3.6))
    A = pd.DataFrame(acc)
    rng = np.random.default_rng(1)
    for (g, st), q in (A.groupby(["g", "set"]) if len(A) else []):
        if len(q) < MIN_N:   # variant A: a group of 1-4 segments would reveal TomTom values of single objects in the public repo
            rep["segmenty"].setdefault(g, {})[st] = dict(n=int(len(q)), ukryte=f"n < {MIN_N}")
            continue
        ratio = (q.model_kmh / q.tt_kmh).to_numpy()
        bs = [np.median(rng.choice(ratio, len(ratio))) for _ in range(2000)]
        rep["segmenty"].setdefault(g, {})[st] = dict(n=int(len(q)), model_do_tomtom_mediana=round(float(np.median(ratio)), 3),
                                                     ci95=[round(float(np.percentile(bs, 2.5)), 3), round(float(np.percentile(bs, 97.5)), 3)],
                                                     tomtom_do_limitu_mediana=round(float(np.median(q.tt_kmh / q.limit_kmh)), 3),
                                                     model_do_limitu=round(float(np.median(q.model_kmh / q.limit_kmh)), 3))
    rep["segmenty_przyjete"] = int(len(A)); rep["segmenty_zapytane"] = int(len(seg))
    return rep


def prep():
    L, xy = network()
    L["u_x"], L["u_y"], L["v_x"], L["v_y"] = xy[L.u, 0], xy[L.u, 1], xy[L.v, 0], xy[L.v, 1]
    S = pd.read_csv(OUT / "sample.csv")
    res, seg = model_side(L, xy, S)
    return L, xy, S, res, seg


def cmd_selftest():
    L, xy, S, res, seg = prep()
    R = res["C4b"]
    tt_route = {}
    for (i, key), (t, length) in R.items():
        if key == "free":
            continue
        tt_route[(i, key)] = dict(t=t, t_free=R[(i, "free")][0], length=R[(i, "free")][1])
    tt_flow = {}
    for r in seg.itertuples():
        lk = L.loc[L.id == r.link].iloc[0]
        lon, lat = TO_WGS.transform([lk.u_x, lk.v_x], [lk.u_y, lk.v_y])
        tt_flow[r.id] = dict(ffs=r.fs * 3.6, coords=list(zip(lon, lat)))
    rep = compare(S, {"C4b": R}, seg, tt_route, tt_flow, L)
    for st, r in rep["pary"]["C4b"].items():
        for w, x in r.items():
            assert x["n"] > 0 and x["iloraz_mediana"] == 1.0 and x["mape"] < 0.1, (st, w, x)
    assert rep["korytarze"]["C4b"] == rep["korytarze"]["TomTom"], rep["korytarze"]
    assert rep["segmenty_przyjete"] == len(seg), (rep["segmenty_przyjete"], len(seg))
    assert all(v.get("model_do_tomtom_mediana", 1.0) == 1.0 for g in rep["segmenty"].values() for v in g.values())
    print("selftest ok:", rep["segmenty_przyjete"], "segments,", len(R), "model routes; corridor profile C4b:", rep["korytarze"]["C4b"])


# ---------------------------------------------------------------------------------------------------------------------
def api_key():
    if os.environ.get("TOMTOM_API_KEY"):
        return os.environ["TOMTOM_API_KEY"]
    for p in (Path(".env"), Path("../matsim-kutno/.env")):
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.startswith("TOMTOM_API_KEY="):
                    return line.split("=", 1)[1].strip().strip("\"'") or None
    return None


def used(day=None):
    n = 0
    for f in (OUT / "fetch_tomtom.tsv", KUTNO_LOG):
        if f.exists():
            n += sum(1 for line in f.open(encoding="utf-8") if day is None or line.startswith(day))
    return n


def used_lodz():
    f = OUT / "fetch_tomtom.tsv"
    return sum(1 for _ in f.open(encoding="utf-8")) if f.exists() else 0


def requests(S, test, routes_only=False):
    R = []
    rt = lambda r, when: (f"https://api.tomtom.com/routing/1/calculateRoute/{r.olat},{r.olon}:{r.dlat},{r.dlon}/json",
                          dict(departAt=f"{DAY}T{when}:00{TZ}", computeTravelTimeFor="all", traffic="true", routeType="fastest",
                               travelMode="car", routeRepresentation="summaryOnly"))
    for r in S[S.kind == "para"].itertuples():
        for w, hm in WHEN.items():
            R.append(("route", *rt(r, hm), (r.id, w)))
    for r in S[S.kind == "korytarz"].itertuples():
        for h in CORR_H:
            R.append(("route", *rt(r, f"{h:02d}:30"), (r.id, f"h{h}")))
    for r in S[S.kind == "segment"].itertuples() if not routes_only else ():   # --routes: re-check of variants, free speeds unchanged
        R.append(("flow", "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/22/json",
                  dict(point=f"{r.olat},{r.olon}", unit="kmph"), (r.id, None)))
    if test:   # one pair x 3 windows, one corridor hour, two segments
        R = [x for x in R if x[0] == "route"][:3] + [x for x in R if x[3][1] == "h7"][:1] + [x for x in R if x[0] == "flow"][:2]
    return R


def cmd_fetch(test):
    L, xy, S, res, seg = prep()
    R = requests(S, test, "--routes" in sys.argv)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    print(f"requests {len(R)}; Lodz so far {used_lodz()}/{BUDGET}; key today UTC {used(today)}/{BUDGET_DAY}")
    if used_lodz() + len(R) > BUDGET or used(today) + len(R) > BUDGET_DAY:
        sys.exit("budget exceeded, stop")
    key = api_key()
    if not key:
        sys.exit("no TOMTOM_API_KEY")
    tt_route, tt_flow, codes = {}, {}, {}
    n = used_lodz()
    with (OUT / "fetch_tomtom.tsv").open("a", encoding="utf-8") as log:
        for kind, ep, p, (i, key_) in R:
            url, masked = ep + "?" + urllib.parse.urlencode({**p, "key": key}), ep + "?" + urllib.parse.urlencode({**p, "key": "***"})
            for attempt in range(5):
                t0 = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                try:
                    with urllib.request.urlopen(url, timeout=60) as resp:
                        code, body = resp.status, resp.read().decode("utf-8")
                except urllib.error.HTTPError as e:
                    code, body = e.code, ""
                n += 1
                assert key not in masked
                log.write(f"{t0}\t{code}\t{n}\t{kind}\t{masked}\n"); log.flush()
                if code in (401, 403):
                    sys.exit(f"HTTP {code}, stop after {n}")
                if code != 429:
                    break
                time.sleep(2 ** attempt)
            codes[code] = codes.get(code, 0) + 1
            if code != 200:
                continue
            b = json.loads(body)
            if kind == "route":
                s = b["routes"][0]["summary"]
                tt_route[(i, key_)] = dict(t=s["historicTrafficTravelTimeInSeconds"], t_free=s["noTrafficTravelTimeInSeconds"], length=s["lengthInMeters"])
            else:
                f = b["flowSegmentData"]
                tt_flow[i] = dict(ffs=f["freeFlowSpeed"], coords=[(c["longitude"], c["latitude"]) for c in f["coordinates"]["coordinate"]])
            time.sleep(1 / QPS)
    rep = compare(S, res, seg, tt_route, tt_flow, L)
    rep["http"] = codes; rep["test"] = test; rep["requests"] = len(R)
    name = "metrics_test.json" if test else "metrics.json"
    (OUT / name).write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(rep, indent=1, ensure_ascii=False)[:3000])
    if not test:
        chart(rep)
        scatter_local(S, res, tt_route)


def chart(rep):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.style.use("dark_background")
    fig, ax = plt.subplots(1, 2, figsize=(13, 5.6))
    k = rep["korytarze"]; h = k["godziny"]
    ax[0].plot(h, k["TomTom"], "o-", color="#e0a040", label="TomTom (typowy wtorek)")
    for tag, c in (("C4b", "#4fa3e0"), ("N1", "#a0a0a0")):
        ax[0].plot(h, k[tag], "o-", color=c, label=f"model {tag}")
    rt = json.loads(Path("reports/przeglad/predkosci_rt.json").read_text(encoding="utf-8")).get("profile")
    if isinstance(rt, str):
        import ast; rt = ast.literal_eval(rt)  # stored as repr in that report
    if rt:
        ax[0].plot([r["h"] for r in rt], [r["bus"] for r in rt], "s--", color="#60c060", label="autobusy ZDiT (RT, 2026-12-08)")
    ax[0].set(xlabel="godzina wyjazdu", ylabel="czas / najkrótszy czas w ciągu dnia (mediana)", title=f"Korytarze do centrum (n = {k['n']})")
    ax[0].legend(fontsize=8)
    groups = sorted(rep["segmenty"])
    for j, st in enumerate(("analiza", "walidacja")):
        v = [rep["segmenty"][g].get(st, {}) for g in groups]
        y = [x.get("model_do_tomtom_mediana", np.nan) for x in v]
        e = np.array([[yy - x["ci95"][0], x["ci95"][1] - yy] if "ci95" in x else [0, 0] for x, yy in zip(v, y)]).T
        ax[1].bar(np.arange(len(groups)) + 0.38 * j, y, 0.38, yerr=e, color=["#4fa3e0", "#2060a0"][j], label=st, capsize=3)
        for i, x in enumerate(v):
            if x:
                ax[1].text(i + 0.38 * j, 0.05, f"n={x['n']}" + ("\nukryte" if "ukryte" in x else ""), ha="center", fontsize=7)
    ax[1].axhline(1, color="w", lw=0.8)
    ax[1].set_xticks(np.arange(len(groups)) + 0.19, groups)
    ax[1].set(ylabel="freespeed modelu / freeFlowSpeed TomTom (mediana)", title="Prędkość swobodna wg grup f_g")
    ax[1].legend(fontsize=8)
    fig.text(0.01, 0.01, "Jak czytać: lewy panel = profil godzinowy czasu przejazdu 8 korytarzy do centrum, mediana ilorazu czasu do najkrótszego czasu dnia "
             "(TomTom: typowy czas dla wtorku 12.01.2027; model: najkrótsze trasy po czasach linków z eventów; zielone: spowolnienie autobusów z GTFS-RT). "
             "Prawy = mediana ilorazu prędkości swobodnej modelu do TomTom na segmentach (wąsy: 95% bootstrap), grupy f_g: A autostrady, B drogi poza miastem, "
             "E główne w mieście, F lokalne w mieście.\nŹródło: TomTom Routing i Traffic Flow (tylko agregaty, wariant A), pipeline/tomtom_lodz.py", fontsize=7.5, wrap=True)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(OUT / "tomtom.png", dpi=130)


def scatter_local(S, res, tt_route):
    """Per-pair chart: only in WORK (gitignored), never in the repo (variant A)."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.style.use("dark_background")
    p = S[S.kind == "para"]
    fig, ax = plt.subplots(1, 3, figsize=(15, 5))
    for a, w in zip(ax, WINDOWS):
        m = [res["C4b"][(i, w)][0] / 60 for i in p.id]; o = [tt_route.get((i, w), {}).get("t", np.nan) / 60 for i in p.id]
        a.scatter(m, o, c=["#4fa3e0" if s == "analiza" else "#e0a040" for s in p.set]); mx = np.nanmax(o + m)
        a.plot([0, mx], [0, mx], "w--", lw=0.8); a.set(title=w, xlabel="model C4b [min]", ylabel="TomTom [min]")
    fig.text(0.01, 0.01, "Jak czytać: punkt = para, niebieskie analiza, pomarańczowe walidacja. Plik lokalny, nie do repo (regulamin TomTom).", fontsize=8)
    fig.savefig(WORK / "pary_lokalnie.png", dpi=110)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "chart":   # redraw from the stored aggregates (no requests)
        chart(json.loads((OUT / "metrics.json").read_text(encoding="utf-8"))); sys.exit()
    {"sample": cmd_sample, "model": cmd_model, "selftest": cmd_selftest}.get(c, lambda: cmd_fetch("--test" in sys.argv))()
