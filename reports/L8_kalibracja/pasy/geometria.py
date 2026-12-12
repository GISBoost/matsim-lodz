"""L8 (pasy): przebieg jezdni z OSM zamiast cięciw MATSim. 1) odsunięcie cięciwy od osi jezdni, 2) mapa 2018 dopasowana do prawdziwej geometrii
(reguła jak wersja 2 w pomiary_lodz.py + każda linia 2018 ma własną jezdnię), 3) natężenia vs Qgr z WR-D-23 tab. 5.2.1 (obszar aglomeracji, skrzyżowania).
Użycie: uv run python -W ignore reports/L8_kalibracja/pasy/geometria.py"""
import json, math
from pathlib import Path
import numpy as np, osmium, pandas as pd
from pyproj import Transformer
from shapely import STRtree
from shapely.geometry import LineString, Point

D = Path("reports/L8_kalibracja/pasy"); VAL = Path("scenarios/lodz/validation"); HALF, PAR, MATCH = 60, 30, 15.0
L = pd.read_csv(D / "linki.csv", low_memory=False, dtype={"way": str}); L = L[L.kl.isin(["motorway", "trunk", "primary", "secondary", "tertiary"]) | (L.typ == "unclassified")].reset_index(drop=True)
import gzip
from lxml import etree
ft = {e.get("id"): (e.get("from"), e.get("to")) for _, e in etree.iterparse(gzip.open("scenarios/lodz/network_l8_n1.xml.gz"), tag="link")}
want = set(L.way.dropna()); W = {}
class H(osmium.SimpleHandler):
    def way(self, w):
        if str(w.id) in want: W[str(w.id)] = [(str(n.ref), n.lon, n.lat) for n in w.nodes]
H().apply_file("data/raw/osm/lodzkie-261015.osm.pbf", locations=True)
tr = Transformer.from_crs(4326, 2180, always_xy=True); bad = 0
def geom(r):
    global bad
    ch = LineString([(r.x0, r.y0), (r.x1, r.y1)]); a, b = ft[r.link]; w = W.get(r.way)
    if not w: bad += 1; return ch
    ids = [n[0] for n in w]; c = [(i, j) for i in range(len(ids)) if ids[i] == a for j in range(len(ids)) if ids[j] == b and i != j]
    if not c: bad += 1; return ch
    i, j = min(c, key=lambda q: abs(q[0] - q[1])); s = w[i:j + 1] if i < j else w[j:i + 1][::-1]
    return LineString(tr.transform(p[1], p[2]) for p in s)
L["g"] = [geom(r) for r in L.itertuples()]; L["ch"] = [LineString([(r.x0, r.y0), (r.x1, r.y1)]) for r in L.itertuples()]
L["off"] = [g.hausdorff_distance(c) for g, c in zip(L.g, L.ch)]
print("linki bez geometrii OSM:", bad, "z", len(L))
for k in ("motorway", "trunk", "primary", "secondary", "tertiary"):
    q = L[L.kl == k]; print(k, "odsunięcie cięciwy: >10 m", f"{(q.off > 10).mean():.1%} linków, {q.dl[q.off > 10].sum() / q.dl.sum():.1%} km; >15 m {q.dl[q.off > 15].sum() / q.dl.sum():.1%} km; maks. {q.off.max():.0f} m")

t77 = Transformer.from_crs(2177, 2180, always_xy=True); S = []
for f in json.loads(Path("data/raw/halas/akustyczna2018_drogi.json").read_text(encoding="utf-8"))["features"]:
    a = f["attributes"]
    for p in f["geometry"]["paths"]:
        g = LineString(zip(*t77.transform([q[0] for q in p], [q[1] for q in p])))
        if g.length >= 30: S.append((a["OBJECTID"], g, 12 * (a["LD"] + a["CD"]) + 4 * (a["LE"] + a["CE"]) + 8 * (a["LN"] + a["CN"])))
sg = [s[1] for s in S]; sq = np.array([s[2] for s in S], float); st = STRtree(sg); city = __import__("geopandas").read_file("scenarios/lodz/area/gmina.geojson").geometry.iloc[0]
def cross(tl, br, gs, idx):
    out = []
    for i in idx:
        p = tl.intersection(gs[i])
        if p.is_empty: continue
        p = p if p.geom_type == "Point" else p.representative_point(); t = gs[i].project(p)
        u, w = gs[i].interpolate(max(t - 5, 0)), gs[i].interpolate(min(t + 5, gs[i].length))
        d = (math.degrees(math.atan2(w.x - u.x, w.y - u.y)) - br) % 180
        if min(d, 180 - d) <= PAR: out.append((int(i), tl.project(p)))
    return out
def match(gs, strict):
    tree = STRtree(gs); rows = []
    for k, (oid, g, _) in enumerate(S):
        m = g.interpolate(.5, normalized=True)
        if not city.contains(m): continue
        a, b = g.interpolate(.45, normalized=True), g.interpolate(.55, normalized=True); br = math.degrees(math.atan2(b.x - a.x, b.y - a.y)) % 360
        n = math.radians(br + 90); tl = LineString([(m.x - math.sin(n) * HALF, m.y - math.cos(n) * HALF), (m.x + math.sin(n) * HALF, m.y + math.cos(n) * HALF)])
        ob = cross(tl, br, sg, st.query(tl, predicate="intersects")); ls = cross(tl, br, gs, tree.query(tl, predicate="intersects"))
        if not ob: continue
        near = {i: min((abs(p - q), j) for j, (_, p) in enumerate(ob)) for i, q in ls}  # link -> najbliższa linia 2018
        keep = {i: j for i, (d, j) in near.items() if d <= MATCH}
        ok = (set(keep.values()) == set(range(len(ob)))) if strict else all(any(abs(p - q) <= MATCH for _, q in ls) for _, p in ob)
        if ok and keep: rows.append((oid, round(m.x), round(m.y), sq[[i for i, _ in ob]].sum(), len(ob), " ".join(L.link.iloc[i] for i in keep)))
    return pd.DataFrame(rows, columns="oid x y sdr lines links".split())
vol = [pd.read_csv(f"reports/L8_kalibracja/walidacja_v2_N1cv_{s}/link_volumes.csv.gz").set_index("link").vol_100pct for s in ("s4711", "s1")]
V = ((vol[0].reindex(L.link).fillna(0).to_numpy() + vol[1].reindex(L.link).fillna(0).to_numpy()) / 2); V = dict(zip(L.link, V)); I = L.set_index("link")
rm = lambda q: f"n={len(q)} %RMSE {np.sqrt(((q.m - q.sdr) ** 2).mean()) / q.sdr.mean() * 100:.1f} suma {q.m.sum() / q.sdr.sum():.3f}"
for lab, gs, strict in (("cięciwy, reguła v2", list(L.ch), False), ("cięciwy + linia ma własną jezdnię", list(L.ch), True), ("geometria OSM + własna jezdnia (v3)", list(L.g), True)):
    q = match(gs, strict); q["m"] = q.links.map(lambda s: sum(V[l] for l in s.split())); q["sdr"] = q.sdr.astype(float); q = q[q.sdr > 0].copy()
    q["main"] = q.links.map(lambda s: max(s.split(), key=lambda l: ({"motorway": 5, "trunk": 4, "primary": 3, "secondary": 2, "tertiary": 1}.get(I.kl[l], 0), I.pasy[l])))
    q["kl"] = q.main.map(I.kl); q["ulica"] = q.main.map(I["name"]); print(lab, "|", rm(q), "|", "; ".join(f"{k}: {rm(q[q.kl == k])}" for k in ("motorway", "primary", "secondary", "tertiary")))

# --- WR-D-23 tab. 5.2.1, obszar aglomeracji, drogi ze skrzyżowaniami, Qmax [tys./dobę]; ZAŁOŻENIE: primary = GP, secondary = G, tertiary = Z ----
Q = {("primary", "1/2"): 15, ("primary", "2/2"): 39, ("primary", "2/3"): 58, ("primary", "2/4"): 78, ("secondary", "1/2"): 11, ("secondary", "2/2"): 31, ("secondary", "2/3"): 45,
     ("tertiary", "1/2"): 7, ("tertiary", "2/2"): 21, ("tertiary", "2/3"): 32, ("motorway", "2/2"): 66, ("motorway", "2/3"): 104}
def ppd(s):
    ls = s.split(); p = [I.pasy[l] for l in ls]
    if len(ls) != 2: return None
    return "1/2" if sum(p) <= 2 else f"2/{int(min(p))}"
q["ppd"] = q.links.map(ppd); q["Qmax"] = [Q.get((k, p), np.nan) for k, p in zip(q.kl, q.ppd)]; z = q[q.Qmax.notna()]
q.to_csv(D / "przekroje_osmgeom.csv", index=False, lineterminator="\n")
t = z.groupby(["kl", "ppd"]).apply(lambda g: pd.Series({"n": len(g), "Qmax_tys": g.Qmax.iloc[0], "pomiar_sr": g.sdr.mean() / 1e3, "model_sr": g.m.mean() / 1e3, "model_do_pomiaru": g.m.sum() / g.sdr.sum(),
     "pomiar>Qmax_%": (g.sdr > g.Qmax * 1e3).mean() * 100, "model>Qmax_%": (g.m > g.Qmax * 1e3).mean() * 100})).round(2); print(t.to_string()); t.to_csv(D / "wrd23_porownanie.csv", lineterminator="\n")
u = q[q.kl.isin(["motorway", "primary"])].assign(e2=lambda g: (g.m - g.sdr) ** 2).groupby("ulica").agg(n=("m", "size"), pomiar=("sdr", "median"), model=("m", "median"), ppd=("ppd", lambda s: s.mode().iloc[0] if len(s.mode()) else ""), e2=("e2", "sum"))
u["udz"] = u.e2 / u.e2.sum(); u["iloraz"] = u.model / u.pomiar; print(u.sort_values("e2", ascending=False).drop(columns="e2").head(14).round(2).to_string())
