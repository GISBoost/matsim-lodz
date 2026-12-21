"""L5: lokalizacje i plans.xml.gz Łodzi (metoda Kutna: D7, D9, D11, D16, D17, D28, D29, D30, D32, D34, D36) z seeda.

Wejścia: F2 (sieć, obszar), F3 (scenarios/lodz/demand/*.csv), OSM (osm_features.py), BREC 2021 (obwody łódzkie, rejony PL).
Uruchom: uv run python -W ignore pipeline/plans.py [plans.xml.gz [sample [klucz=wartość ...]]]
  (sample nadpisuje config, np. 1.0 dla F6; klucz=wartość nadpisuje [plans], np. jobs_total=17486 dla D17/C)
Wyjścia: scenarios/lodz/plans.xml.gz (domyślnie), scenarios/lodz/plans_meta.csv (osoba -> źródło, obwód/gmina, budynki).
"""
from read_cache import cached
import gzip
import json
import sys
from collections import defaultdict
import tomllib
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
from lxml import etree
from shapely import STRtree
from shapely.geometry import LineString, Point

import time as _time
_T0 = _time.time()
_tick = lambda m: print(f"[plans {_time.time() - _T0:6.1f} s] {m}", file=sys.stderr, flush=True)  # D30: stage timing
cfg = tomllib.loads(Path("config/lodz.toml").read_text(encoding="utf-8"))
A, P = cfg["area"], cfg["plans"]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("scenarios/lodz/plans.xml.gz")
if len(sys.argv) > 2:
    P["sample"] = float(sys.argv[2])
for kv in sys.argv[3:]:
    k, v = kv.split("=")
    P[k] = type(P[k])(v)
rng = np.random.default_rng(P["seed"])
from pyproj import Transformer
KUTNO_CENTRE = Point(Transformer.from_crs(4326, 2180, always_xy=True).transform(19.4560, 51.7766))  # Łódź: plac Wolności (nazwa zmiennej jak w Kutnie)

# --- geometrie --------------------------------------------------------------------------------------
area = gpd.read_file("scenarios/lodz/area/network_area.geojson").geometry.iloc[0]
gmina_city = gpd.read_file("scenarios/lodz/area/gmina.geojson").geometry.iloc[0]
g10 = cached(pyogrio.read_dataframe, "data/raw/brec/gml/AreaStatisticalUnit_10.xml",
                             columns=["LocationString", "thematicId|ThematicIdentifier|identifier"]).to_crs("EPSG:2180")
g10["uid"] = g10["thematicId|ThematicIdentifier|identifier"].astype(int)
obwody = g10[g10.LocationString.astype(str).str.zfill(7).isin(A["city_brec"]) & (g10.uid > 999_999)].set_index("uid").geometry
# Łódź: obwody z tabeli BREC bez geometrii (demand.py, f3_demand.json) dostają geometrię swojego rejonu (ZAŁOŻENIE)
_miss = sorted(set(pd.read_csv("scenarios/lodz/demand/workers_by_obwod.csv").obwod_id) - set(obwody.index))
obwody = pd.concat([obwody, g10.set_index("uid").geometry.reindex([o // 10 for o in _miss]).set_axis(_miss)])
assert obwody.notna().all(), _miss
_src, _gc = Path("data/raw/brec/rej_pl/SU_BREC_2021_REJ.shp"), Path("output/cache/gminy_dissolved.pkl")  # D30: dissolve takes ~20 s, cache it
if _gc.exists() and _gc.stat().st_mtime >= _src.stat().st_mtime:
    gminy = pd.read_pickle(_gc)
else:
    gminy = gpd.read_file(_src, columns=["GMINA"]).dissolve(by="GMINA").geometry
    _gc.parent.mkdir(parents=True, exist_ok=True); gminy.to_pickle(_gc)


def gmina_geom(code):
    """Miasta na prawach powiatu (Łódź, Warszawa...) mają w BREC kody dzielnic: łączymy po kodzie powiatu."""
    if code in gminy.index:
        return gminy[code]
    parts = gminy[gminy.index.str[:4] == code[:4]]
    assert len(parts) and code[2] == "6", code  # kod powiatu 6x = miasto na prawach powiatu
    return parts.union_all()


b = cached(gpd.read_file, "scenarios/lodz/osm/features.gpkg", layer="buildings")
lu = cached(gpd.read_file, "scenarios/lodz/osm/features.gpkg", layer="landuse")
b["pt"] = b.geometry.representative_point()
b["area_m2"] = b.geometry.area
pts = b.set_geometry("pt")


def in_landuse(kinds):
    return pts.index.isin(gpd.sjoin(pts[["pt"]], lu[lu.landuse.isin(kinds)][["geometry"]], predicate="within").index)


b["residential"] = b.building.isin(P["residential_buildings"]) | ((b.building == "yes") & in_landuse(["residential"])
                                                                   & b.amenity.isna() & b.shop.isna() & b.office.isna())
b["work_any"] = (b.building.isin(P["work_buildings"]) | b.amenity.notna() | b.shop.notna() | b.office.notna()
                 | ((b.building == "yes") & in_landuse(P["work_landuse"])))
if P.get("work_weight", "osm_area") == "bdot_jobs":  # D38e: weight of a workplace = BDOT floor area / m2 per job of its function (HCA 2015), not the OSM footprint
    _bw = cached(pyogrio.read_dataframe, P["home_bdot"], encoding="utf-8", columns=["KATEGORIAISTNIENIA", "PRZEWAZAJACAFUNKCJABUDYNKU", "LICZBAKONDYGNACJI"])
    _bw = _bw[_bw.KATEGORIAISTNIENIA == "eksploatowany"]
    _j = gpd.sjoin(pts[b.work_any][["pt"]], _bw[["PRZEWAZAJACAFUNKCJABUDYNKU", "LICZBAKONDYGNACJI", "geometry"]], predicate="within")
    _j = _j[~_j.index.duplicated()]
    _fn = _j.PRZEWAZAJACAFUNKCJABUDYNKU
    _m2 = _fn.map(lambda f: next((v for k, v in P["work_m2_per_job"].items() if f in P["work_m2_groups"][k]), P["work_m2_per_job"]["other"]))
    _res = _fn.isin(P["home_bdot_functions"])   # shop or office in a residential building: ground floor only
    _area = _bw.geometry.area.reindex(_j.index_right).to_numpy() * np.where(_res, 1, _bw.LICZBAKONDYGNACJI.fillna(1).clip(lower=1).reindex(_j.index_right).to_numpy())
    b.loc[b.work_any, "area_m2"] = b.area_m2[b.work_any] / P["work_m2_per_job"]["other"]   # no BDOT building: OSM footprint, one storey
    b.loc[_j.index, "area_m2"] = _area / np.where(_res, P["work_m2_per_job"]["retail"], _m2.to_numpy())
    print(f"D38e work weights: {len(_j)} of {int(b.work_any.sum())} workplaces in a BDOT building; jobs (weight sum) {b.area_m2[b.work_any].sum():.0f}")
b["work"] = b.work_any & b.pt.within(gmina_city)
b.loc[b.work, "residential"] = False
homes_b = b[b.residential].set_geometry("pt")
homes_b["hid"] = [f"osm_{i}" for i in homes_b.osm_id]
if P["home_source"] == "bdot":  # D28/G3: dom = budynek BDOT10k jedno- lub wielorodzinny, waga = obrys × kondygnacje (area_m2 to tu waga)
    bd = cached(pyogrio.read_dataframe, P["home_bdot"], encoding="utf-8", columns=["LOKALNYID", "KATEGORIAISTNIENIA", "PRZEWAZAJACAFUNKCJABUDYNKU",
                                                                          "LICZBAKONDYGNACJI"])
    bd = bd[(bd.KATEGORIAISTNIENIA == "eksploatowany") & bd.PRZEWAZAJACAFUNKCJABUDYNKU.isin(P["home_bdot_functions"])].copy()
    assert bd.LOKALNYID.is_unique and len(bd), "BDOT: brak budynków mieszkalnych albo powtórzone LOKALNYID"
    bd["area_m2"] = bd.geometry.area * bd.LICZBAKONDYGNACJI.fillna(1).clip(lower=1)
    bd["hid"] = "bdot_" + bd.LOKALNYID.astype(str)
    homes_b = bd.assign(pt=bd.geometry.representative_point()).set_geometry("pt")[["hid", "area_m2", "pt"]]
work_b = b[b.work].reset_index(drop=True)
work_out_b = b[b.work_any & ~b.work].set_geometry("pt")  # D17/O1: praca wyjeżdżających w gminach powiatu


def pick_buildings(cands, k):
    """k budynków losowanych ze zwracaniem, wagi = powierzchnia obrysu (D7, D11)."""
    i = rng.choice(len(cands), size=k, p=(cands.area_m2 / cands.area_m2.sum()).to_numpy())
    return cands.iloc[i]


def random_point(poly):
    x0, y0, x1, y1 = poly.bounds
    while True:
        p = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
        if poly.contains(p):
            return p


_tick("geometrie i budynki")
# --- wjazdy na granicy sieci (D9) --------------------------------------------------------------------
nodes, entry, snap, nbr, lk = {}, [], [], defaultdict(set), {}
etype = {}  # D37: road class of the border link candidates
with gzip.open("scenarios/lodz/network.xml.gz", "rb") as f:
    for _, el in etree.iterparse(f, tag=("node", "link")):
        if el.tag == "node":
            nodes[el.get("id")] = Point(float(el.get("x")), float(el.get("y")))
        else:
            t = {a.get("name"): a.text for a in el.iter("attribute")}.get("type")
            lk[el.get("id")] = (el.get("from"), el.get("to"), float(el.get("length")), float(el.get("freespeed")))
            nbr[el.get("from")].add(el.get("to")); nbr[el.get("to")].add(el.get("from"))
            if t in P["entry_road_types"]:
                entry.append((el.get("id"), el.get("from"), el.get("to")))
                etype[el.get("id")] = t
            if t not in P["snap_exclude_types"]:
                snap.append((el.get("id"), el.get("from"), el.get("to")))
        el.clear()
snap_ids = [l for l, _, _ in snap]
snap_tree = STRtree([LineString([nodes[a_], nodes[b_]]) for _, a_, b_ in snap])


def snap_links(xs, ys):
    """R3/E5: najbliższy link sieci bez autostrad, ekspresówek i łącznic (zamiast przypinania przez MATSim)."""
    src, dst = snap_tree.query_nearest([Point(x, y) for x, y in zip(xs, ys)], all_matches=False)
    assert (src == np.arange(len(src))).all()
    return [snap_ids[i] for i in dst]


_tick("siec")
# --- D29: kierunek linku przypięcia wg trasy swobodnej (bez zawrotki na początku i końcu trasy) ---------------------
# Aktywność ma jeden link; na ulicy dwukierunkowej połowa agentów dostawała kierunek przeciwny do celu i zawracała (35% podróży).
# snap_mode = "route": kandydaci = najbliższy link i jego link odwrotny, wybór po najkrótszej trasie swobodnej (length/freespeed).
# Start liczy się od końca linku odjazdu, cel od początku linku przyjazdu wraz z jego przejechaniem (jak QSim). "nearest" = R9.
_by_nodes = {(lk[l][0], lk[l][1]): l for l in snap_ids}
REV = {l: _by_nodes.get((lk[l][1], lk[l][0])) for l in snap_ids}  # link odwrotny (ta sama para węzłów), jeśli jest w puli przypięcia
if P["snap_mode"] == "route":
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    nid = {n: i for i, n in enumerate(nodes)}
    best = {}
    for l, (a_, b_, ln, fs) in lk.items():
        best[(nid[a_], nid[b_])] = min(best.get((nid[a_], nid[b_]), 1e18), ln / fs)
    gr = csr_matrix(([v for v in best.values()], ([k[0] for k in best], [k[1] for k in best])), shape=(len(nid), len(nid)))
    _row = {}
    import sp_pool
    sp_pool.start(gr)  # D30: workers start while persons are drawn

    def _t(n1, n2):
        i = nid[n1]
        if i not in _row:
            _row[i] = dijkstra(gr, directed=True, indices=i)
        return _row[i][nid[n2]]

    def _prefetch(links):
        """D30: rows of all source nodes a loop will need, computed in parallel (sp_pool) instead of one by one in _t."""
        need = sorted({nid[lk[l][1]] for l in links if isinstance(l, str)} - _row.keys())
        if len(need) > 50:
            import sp_pool
            _row.update(sp_pool.rows(gr, need))

    def cost(a, b):
        """czas swobodny: odjazd z linku a (od jego końca) do przyjazdu na link b (z jego przejechaniem)"""
        return _t(lk[a][1], lk[b][0]) + lk[b][2] / lk[b][3]

    def cand_lists(xs, ys):
        src, dst = snap_tree.query_nearest([Point(x, y) for x, y in zip(xs, ys)], all_matches=True)
        out = [set() for _ in xs]
        for s_, d_ in zip(src, dst):
            out[s_].add(snap_ids[d_])
        for c in out:
            c |= {REV[l] for l in list(c) if REV.get(l)}
        return [sorted(c) for c in out]


interior = area.buffer(-P["entry_zone_m"])
# audyt G5/K1: PBF obejmuje tylko łódzkie, więc DK92 (zach.) i DK60 (płn.) kończą się ślepo 1,9-2,3 km przed krawędzią obszaru.
# Ślepy koniec (węzeł z jednym sąsiadem) drogi wjazdowej to też granica sieci.
dead = {n for n, s in nbr.items() if len(s) == 1}
edge = lambda n: n in dead or not interior.contains(nodes[n])
border_links = entry
entry = pd.DataFrame([dict(link=l, x=nodes[b_].x, y=nodes[b_].y) for l, a_, b_ in border_links
                      if edge(a_) and area.contains(nodes[b_])
                      and nodes[b_].distance(KUTNO_CENTRE) < nodes[a_].distance(KUTNO_CENTRE)])
# D17/O1: wyjazd = lustro wjazdu (link tych klas kończący się w strefie granicy, skierowany od Kutna)
exits = pd.DataFrame([dict(link=l, x=nodes[b_].x, y=nodes[b_].y) for l, a_, b_ in border_links
                      if edge(b_) and area.contains(nodes[a_])
                      and nodes[b_].distance(KUTNO_CENTRE) > nodes[a_].distance(KUTNO_CENTRE)])
assert len(entry) and len(exits), "brak linków wjazdowych/wyjazdowych"
pd.concat([entry.assign(kind="entry"), exits.assign(kind="exit")]).to_csv(  # D19/K2-2: strefy graniczne tła
    "scenarios/lodz/demand/border_links.csv", index=False, lineterminator="\n")

_tick("graf D29")
# --- liczebności: largest remainder, żeby suma = round(sample x całość) --------------------------------
ob = pd.read_csv("scenarios/lodz/demand/workers_by_obwod.csv")
inb = pd.read_csv("scenarios/lodz/demand/inbound_by_gmina.csv", dtype={"home": str})
outb = pd.read_csv("scenarios/lodz/demand/outbound_by_gmina.csv", dtype={"work": str})
strata = pd.concat([
    pd.DataFrame({"kind": "resident", "key": ob.obwod_id.astype(str), "n": ob[f"work_in_city_{P['variant']}"]}),
    pd.DataFrame({"kind": "commuter", "key": inb.home, "n": inb.n.astype(float)}),
    pd.DataFrame({"kind": "outbound", "key": outb.work, "n": outb.n.astype(float)}),  # D17/O1
], ignore_index=True)


def border_road(code, links, inbound):
    """Border link of a gmina outside the network. border_choice = "time" (D37): shortest free-flow time between the gmina centroid and the
    centre of Lodz; "nearest" = nearest link in a straight line (D9), which sent Warsaw commuters through road 705 instead of the A2."""
    c = gmina_geom(code).centroid
    d = np.hypot(links.x - c.x, links.y - c.y)
    if P["border_choice"] == "nearest":
        return links.iloc[(d ** 2).idxmin()]
    # ponytail: one road per gmina (to the centre, not to the own workplace); choose per person if the split between roads matters
    outer = [nodes[lk[l][0 if inbound else 1]] for l in links.link]
    out = OUTSIDE.times(c.x, c.y, code.startswith("10"), [(p.x, p.y) for p in outer], inbound)
    inn = links.link.map(lambda l: _t(lk[l][1], CENTRE_NODE) if inbound else _t(CENTRE_NODE, lk[l][0]))
    tot = out + inn.to_numpy()
    assert np.isfinite(tot).any(), f"no border road for gmina {code}"
    return links.iloc[int(np.argmin(tot))]


# D37: outside speed of a road class = length-weighted free speed of that class in the network
_cl = pd.DataFrame([(etype[l], lk[l][2], lk[l][2] / lk[l][3]) for l in etype], columns=["t", "m", "s"]).groupby("t").sum()
V_CLASS = (_cl.m / _cl.s).to_dict()
if P["border_choice"] == "time":
    from border_roads import Outside
    OUTSIDE = Outside(interior, V_CLASS, P["day_detour"])
CENTRE_NODE = min((lk[l][0] for l in snap_ids), key=lambda n: nodes[n].distance(KUTNO_CENTRE))

# D16/B, D17/O1: gminy spoza powiatu z centroidem dalej niż max_border_km od najbliższego wjazdu (wyjazdu) pomijamy
def border_dist(code, links):
    c = gmina_geom(code).centroid
    return float(np.sqrt((links.x - c.x) ** 2 + (links.y - c.y) ** 2).min())


ext = (strata.kind != "resident") & ~strata.key.str.startswith(tuple(A["teryt_lom"]))
strata["border_km"] = 0.0
strata.loc[ext, "border_km"] = [border_dist(k, entry if kind == "commuter" else exits) / 1000
                                for k, kind in zip(strata.key[ext], strata.kind[ext])]
strata["excluded"] = strata.border_km > P["max_border_km"]
strata["n_model"] = strata.n.where(~strata.excluded, 0)
# D17/C: miejsca pracy w Kutnie (mieszkańcy + przyjeżdżający) skalowane jednym współczynnikiem do jobs_total
jobs = strata.kind != "outbound"
if P["jobs_total"]:
    strata.loc[jobs, "n_model"] *= P["jobs_total"] / strata.n_model[jobs].sum()
# D19/K1-1: jadący autem w dzień roboczy = n × udział auta × (1 − praca z domu), wszystkie rodzaje jednakowo
strata["n_model"] *= P["car_share"] * (1 - P["work_from_home"])
exact = strata.n_model * P["sample"]
strata["agents"] = np.floor(exact).astype(int)
target = round(exact.sum())
rest = (exact - strata.agents).sort_values(ascending=False, kind="stable")
strata.loc[rest.index[:target - strata.agents.sum()], "agents"] += 1
assert strata.agents.sum() == target

_tick("liczebnosci")
# --- osoby -------------------------------------------------------------------------------------------
powiat = tuple(A["teryt_lom"])  # D2: gminy ŁOM (prefiksy TERYT)
people = []  # (id, kind, key, home_x, home_y, home_link, home_src, border_m)
_homes = {}


_hob = gpd.sjoin(homes_b.set_geometry("pt")[["pt"]], gpd.GeoDataFrame(geometry=obwody, crs=2180), predicate="within")
_hob = _hob.groupby("index_right").groups  # obwód -> indeksy budynków (jeden sjoin zamiast within na obwód; 3 839 obwodów Łodzi)


_trees = {}


def _inside(df, geom):
    """D30: df[df.pt.within(geom)] via a cached STRtree (same rows, same order)."""
    if id(df) not in _trees:
        _trees[id(df)] = (df, STRtree(df.pt.values))
    return df.iloc[np.sort(_trees[id(df)][1].query(geom, predicate="contains"))]


def homes_in(obwod):
    if obwod not in _homes:
        c = homes_b.loc[_hob[obwod]] if obwod in _hob else homes_b.iloc[:0]
        if not len(c) and P["home_source"] == "bdot":  # D28: budynek na granicy obwodu ma punkt w sąsiednim (np. 6509902)
            d = homes_b.pt.distance(obwody[obwod])
            if d.min() <= P["home_nearest_max_m"]:
                c = homes_b[d == d.min()]
                print(f"obwód {obwod}: brak domu w obwodzie, najbliższy {c.hid.iloc[0]} w {d.min():.0f} m")
        _homes[obwod] = c
    return _homes[obwod]


for s in strata[strata.agents > 0].itertuples():
    if s.kind == "outbound":  # D17/O1: dom w Kutnie, obwód losowany wagą pracujących (D5); praca dobierana niżej
        p_ob = (ob.employed_base / ob.employed_base.sum()).to_numpy()
        for k, o in enumerate(rng.choice(ob.obwod_id.to_numpy(), size=s.agents, p=p_ob)):
            if len(homes_in(int(o))):
                h = pick_buildings(homes_in(int(o)), 1).iloc[0]
                people.append((f"o{s.key}_{k}", s.kind, s.key, h.pt.x, h.pt.y, None, h.hid, 0.0))
            else:  # jak mieszkańcy: obwód bez budynku mieszkalnego -> losowy punkt
                p = random_point(obwody[int(o)])
                people.append((f"o{s.key}_{k}", s.kind, s.key, p.x, p.y, None, "random_point", 0.0))
        continue
    if s.kind == "resident":
        poly = obwody[int(s.key)]
        cands = homes_in(int(s.key))
    elif s.key.startswith(powiat):
        poly = gmina_geom(s.key)
        cands = _inside(homes_b, poly)
    else:
        c = gmina_geom(s.key).centroid
        e = border_road(s.key, entry, True)
        for k in range(s.agents):
            people.append((f"c{s.key}_{k}", s.kind, s.key, e.x, e.y, e.link, "entry", c.distance(Point(e.x, e.y))))
        continue
    if len(cands):
        for k, h in enumerate(pick_buildings(cands, s.agents).itertuples()):
            people.append((f"{s.kind[0]}{s.key}_{k}", s.kind, s.key, h.pt.x, h.pt.y, None, h.hid, 0.0))
    else:
        for k in range(s.agents):
            p = random_point(poly)
            people.append((f"{s.kind[0]}{s.key}_{k}", s.kind, s.key, p.x, p.y, None, "random_point", 0.0))

meta = pd.DataFrame(people, columns=["person", "kind", "key", "home_x", "home_y", "home_link", "home_src", "border_m"])
assert meta.person.is_unique
inside = meta.kind != "outbound"
w = pick_buildings(work_b, int(inside.sum()))
meta.loc[inside, "work_x"], meta.loc[inside, "work_y"] = w.pt.x.to_numpy(), w.pt.y.to_numpy()
meta.loc[inside, "work_src"] = [f"osm_{i}" for i in w.osm_id]
meta["work_link"] = None
for key, grp in meta[~inside].groupby("key", sort=False):  # D17/O1: praca wyjeżdżających
    if key.startswith(powiat):
        poly = gmina_geom(key)
        cands = _inside(work_out_b, poly)
        if len(cands):
            w = pick_buildings(cands, len(grp))
            meta.loc[grp.index, "work_x"], meta.loc[grp.index, "work_y"] = w.pt.x.to_numpy(), w.pt.y.to_numpy()
            meta.loc[grp.index, "work_src"] = [f"osm_{i}" for i in w.osm_id]
        else:
            for i in grp.index:
                p = random_point(poly)
                meta.loc[i, ["work_x", "work_y", "work_src"]] = p.x, p.y, "random_point"
    else:
        e = border_road(key, exits, False)
        meta.loc[grp.index, ["work_x", "work_y", "work_link", "work_src"]] = e.x, e.y, e.link, "exit"
own = meta.home_link.isna()
own_w = meta.work_link.isna()
meta["home_link_end"] = None
if P["snap_mode"] == "nearest":
    meta.loc[own, "home_link"] = snap_links(meta.home_x[own], meta.home_y[own])
    meta.loc[own_w, "work_link"] = snap_links(meta.work_x[own_w], meta.work_y[own_w])
    meta["home_link_end"] = meta.home_link
    meta["work_link_end"] = meta.work_link
else:
    # D29: dom na starcie i dom na końcu to dwie aktywności, więc mogą mieć różne linki; praca ma jeden link na przyjazd i odjazd.
    # Przyjeżdżający spoza powiatu (wjazd graniczny) kończą dzień na linku wyjazdowym tej samej drogi (lustro wjazdu).
    zroad = pd.read_csv("scenarios/lodz/demand/border_zones.csv").drop_duplicates("link").set_index("link").road
    ex_set = set(exits.link)
    all_by_nodes = {(v[0], v[1]): l for l, v in lk.items()}

    def mirror(l):
        r = all_by_nodes.get((lk[l][1], lk[l][0]))
        if r in ex_set:
            return r
        c = exits[exits.link.map(zroad) == zroad.get(l)]
        if not len(c):
            return l
        x, y = nodes[lk[l][1]].x, nodes[lk[l][1]].y
        return c.iloc[((c.x - x) ** 2 + (c.y - y) ** 2).argmin()].link

    hc = [None] * len(meta); wc = [None] * len(meta)
    ci = meta.index[own]; cj = meta.index[own_w]
    for i, c in zip(ci, cand_lists(meta.home_x[own], meta.home_y[own])):
        hc[i] = c
    for i, c in zip(cj, cand_lists(meta.work_x[own_w], meta.work_y[own_w])):
        wc[i] = c
    hl, hle, wl = [], [], []
    _tick("osoby: przed dijkstra")
    _prefetch([l for c in hc + wc if c for l in c] + list(meta.home_link) + list(meta.work_link))
    _tick(f"osoby: dijkstra, wierszy {len(_row)}")
    for i, r in enumerate(meta.itertuples()):
        Ha = hc[i] if hc[i] is not None else [r.home_link]            # linki odjazdu z domu
        He = hc[i] if hc[i] is not None else [mirror(r.home_link)]    # linki przyjazdu do domu
        W = wc[i] if wc[i] is not None else [r.work_link]
        w = min(W, key=lambda w_: min(cost(a, w_) for a in Ha) + min(cost(w_, d) for d in He))
        hl.append(min(Ha, key=lambda a: cost(a, w))); hle.append(min(He, key=lambda d: cost(w, d))); wl.append(w)
    meta["home_link"], meta["home_link_end"], meta["work_link"] = hl, hle, wl
    meta["work_link_end"] = meta.work_link
    if P["work_split"] == "on":
        # D31 (krok 4A): praca = dwie aktywności (przyjazd, odjazd) z osobnymi linkami, między nimi teleportowana noga walk o długości 0 m.
        # Jedna aktywność ma jeden link, więc dojazd i powrót zawracały przy pracy (52% i 25% podróży, D29). Kierunek przyjazdu dobierany
        # do linku odjazdu z domu, kierunek odjazdu do linku przyjazdu do domu (niezależnie). Wyjeżdżający: odjazd z linku wjazdowego tej drogi.
        en_set = set(entry.link)

        def mirror_in(l):
            r = all_by_nodes.get((lk[l][1], lk[l][0]))
            if r in en_set:
                return r
            c = entry[entry.link.map(zroad) == zroad.get(l)]
            if not len(c):
                return l
            x, y = nodes[lk[l][1]].x, nodes[lk[l][1]].y
            return c.iloc[((c.x - x) ** 2 + (c.y - y) ** 2).argmin()].link

        hl, hle, wl, wle = [], [], [], []
        for i, r in enumerate(meta.itertuples()):
            Ha = hc[i] if hc[i] is not None else [r.home_link]
            He = hc[i] if hc[i] is not None else [mirror(r.home_link)]
            Wa = wc[i] if wc[i] is not None else [r.work_link]
            Wd = wc[i] if wc[i] is not None else [mirror_in(r.work_link)]
            a_, wa_ = min(((x, y) for x in Ha for y in Wa), key=lambda xy: cost(*xy))
            wd_, d_ = min(((x, y) for x in Wd for y in He), key=lambda xy: cost(*xy))
            hl.append(a_); wl.append(wa_); wle.append(wd_); hle.append(d_)
        meta["home_link"], meta["home_link_end"], meta["work_link"], meta["work_link_end"] = hl, hle, wl, wle

_tick(f"osoby (rows {len(_row) if P['snap_mode'] == 'route' else 0} of {len(nodes)} nodes)")
# --- godzina wyjazdu (D10): przedział z udziałem z profilu, jednostajnie w przedziale ---------------------
prof = pd.read_csv(P["departure_profile"])
k = rng.choice(len(prof), size=len(meta), p=(prof.share_pct / prof.share_pct.sum()).to_numpy())
meta["dep_s"] = (prof.from_h.to_numpy()[k] * 3600 + rng.uniform(0, 1, len(meta)) * (prof.to_h - prof.from_h).to_numpy()[k] * 3600).astype(int)
# D16/A: przyjeżdżający spoza powiatu dostają godzinę z profilu jako moment wjazdu na granicę sieci (bez doliczania dojazdu)
meta["start_s"] = meta.dep_s

_tick("godziny")
# --- D19/K2-2: ruch tła (lekkie), O-D z background_od.py, godzina z profilu Lisica --------------------------
# D20: to samo dla ciężkich (heavy_od, prefiks "h", profil heavy_pct). Lekkie losowane pierwsze, więc przy tym samym
# background_od ich plany są identyczne jak bez ciężkich.
BG_COLS = ["person", "o", "d", "o_link", "o_x", "o_y", "d_link", "d_x", "d_y", "start_s"]
border = pd.concat([entry, exits]).drop_duplicates("link").set_index("link")
HEX = gpd.read_file("scenarios/lodz/demand/hex_zones.geojson").set_index("zone").geometry if Path("scenarios/lodz/demand/hex_zones.geojson").exists() else {}
_bld = {}
_ptree = {}


def ends(kind, zone, n, pool=b):
    """n końców podróży w strefie: link graniczny albo budynek gminy z puli (losowanie wagą powierzchni, jak D7/D11)."""
    if kind != "gmina":
        return [zone] * n, [border.x[zone]] * n, [border.y[zone]] * n
    if (zone, len(pool)) not in _bld:
        geom = HEX[zone] if str(zone).startswith("H") else gmina_geom(zone)  # D6: heksy Łodzi z background_od.py
        if len(pool) not in _ptree:  # D30: STRtree query instead of a full within() scan per zone (same rows, same order)
            _ptree[len(pool)] = STRtree(pool.pt.values)
        hit = np.sort(_ptree[len(pool)].query(geom, predicate="contains"))
        c = pool.iloc[hit]
        _bld[(zone, len(pool))] = ((c.area_m2 / c.area_m2.sum()).to_numpy(), c.pt.x.to_numpy(), c.pt.y.to_numpy())
    p_, x_, y_ = _bld[(zone, len(pool))]  # D30: arrays, the same draw as pick_buildings without pandas per OD pair
    i = rng.choice(len(p_), size=n, p=p_)
    return [None] * n, x_[i].tolist(), y_[i].tolist()


def background(path, prefix, profile_col, pool=b):
    if not path:
        return pd.DataFrame(columns=BG_COLS)
    od = pd.read_csv(path, dtype={"o": str, "d": str})
    ex = od.trips_day * P["sample"]
    od["agents"] = np.floor(ex).astype(int)
    rest = (ex - od.agents).sort_values(ascending=False, kind="stable")
    od.loc[rest.index[:round(ex.sum()) - od.agents.sum()], "agents"] += 1
    rows = []
    for r in od[od.agents > 0].itertuples():
        ol, ox, oy = ends(r.o_kind, r.o, r.agents, pool)
        dl, dx, dy = ends(r.d_kind, r.d, r.agents, pool)
        rows += [(f"{prefix}{r.o}_{r.d}_{k}", r.o, r.d, ol[k], ox[k], oy[k], dl[k], dx[k], dy[k]) for k in range(r.agents)]
    bg = pd.DataFrame(rows, columns=BG_COLS[:-1])
    hp = pd.read_csv(P["background_profile"])
    h = rng.choice(len(hp), size=len(bg), p=(hp[profile_col] / hp[profile_col].sum()).to_numpy())
    bg["start_s"] = (hp.hour_from.to_numpy()[h] * 3600 + rng.uniform(0, 3600, len(bg))).astype(int)
    if P["snap_mode"] == "nearest":
        for e in ("o", "d"):
            own = bg[f"{e}_link"].isna()
            bg.loc[own, f"{e}_link"] = snap_links(bg[f"{e}_x"][own], bg[f"{e}_y"][own])
    else:  # D29: kierunki linków początku i końca wg trasy swobodnej; wjazd i wyjazd graniczny zostają
        oc = {i: c for i, c in zip(bg.index[bg.o_link.isna()], cand_lists(bg.o_x[bg.o_link.isna()], bg.o_y[bg.o_link.isna()]))}
        dc = {i: c for i, c in zip(bg.index[bg.d_link.isna()], cand_lists(bg.d_x[bg.d_link.isna()], bg.d_y[bg.d_link.isna()]))}
        ol_, dl_ = [], []
        _prefetch([l for c in oc.values() for l in c] + list(bg.o_link))
        for i, r in bg.iterrows():
            O, D = oc.get(i, [r.o_link]), dc.get(i, [r.d_link])
            a, b_ = min(((a_, d_) for a_ in O for d_ in D), key=lambda ad: cost(*ad))
            ol_.append(a); dl_.append(b_)
        bg["o_link"], bg["d_link"] = ol_, dl_
    assert bg.person.is_unique and len(bg) == round(ex.sum())
    return bg


bg = background(P["background_od"], "t", "light_pct")
hv = background(P["heavy_od"], "h", "heavy_pct", b[b.work_any] if P.get("heavy_ends", "all") == "work" else b)  # audyt D9

_tick("tlo")
# --- D32 (krok 4C): zakupy i usługi mieszkańców, osobne wyjścia home -> shop|service -> home (errands.py, własny seed) ----------------
er = pd.DataFrame()
if P["errands"] == "on" and not (P.get("day_plans", "off") == "on" and P.get("chains", "off") == "off"):  # D30: with day plans the errands are not written (own seed), skip them
    import errands
    er = errands.draw(P, homes_in, gmina_city)
    if P["snap_mode"] == "nearest":
        er["home_link"] = er["home_link_end"] = snap_links(er.home_x, er.home_y)
        er["dst_link"] = snap_links(er.dst_x, er.dst_y)
    else:  # jak D29: dom start i dom koniec to osobne linki, link celu = najkrótsza trasa tam i z powrotem
        hl_, hle_, dl_ = [], [], []
        for H, D in zip(cand_lists(er.home_x, er.home_y), cand_lists(er.dst_x, er.dst_y)):
            d = min(D, key=lambda w_: min(cost(a, w_) for a in H) + min(cost(w_, e) for e in H))
            hl_.append(min(H, key=lambda a: cost(a, d))); hle_.append(min(H, key=lambda e: cost(d, e))); dl_.append(d)
        er["home_link"], er["home_link_end"], er["dst_link"] = hl_, hle_, dl_

_tick("wyjscia")
# --- D35 (wariant c): łańcuchy dnia pracujących mieszkańców, tylko auto (osobny generator chain_seed; "off" = R9.4 bajt w bajt) -------
# GUS Mobilność 2024, tabl. 10, łódzkie: podwożenie–praca / dom–praca = udział dojazdów do pracy z podwiezieniem (escort przed pracą);
# (dom–praca − praca–dom) / dom–praca × udział zakupów i usług wśród celów „dom–inne” = postój po pracy (zakupy/usługi przed powrotem).
# Postój po pracy przejmuje cel i typ wylosowanego osobnego wyjścia D32, które znika: łączna liczba zakupów zostaje zgodna z GUS.
if P.get("chains", "off") == "on":
    meta["esc_x"] = meta["esc_y"] = meta["stop_x"] = meta["stop_y"] = np.nan
    meta["esc_link"] = meta["stop_link"] = meta["stop_type"] = None
    crng = np.random.default_rng(P["chain_seed"])
    res = meta.index[meta.kind == "resident"]
    sch = cached(pyogrio.read_dataframe, P["home_bdot"], encoding="utf-8", columns=["KATEGORIAISTNIENIA", "PRZEWAZAJACAFUNKCJABUDYNKU"])
    sch = sch[(sch.KATEGORIAISTNIENIA == "eksploatowany") & (sch.PRZEWAZAJACAFUNKCJABUDYNKU == P["chain_escort_function"])]
    sch = sch.geometry.representative_point()
    sch = sch[sch.within(gmina_city)].reset_index(drop=True)
    esc = crng.choice(res, size=round(P["chain_escort_share"] * len(res)), replace=False)
    near = sch.iloc[[int(sch.distance(Point(x, y)).idxmin()) for x, y in zip(meta.home_x[esc], meta.home_y[esc])]]  # ZAŁOŻENIE: najbliższa szkoła
    meta.loc[esc, "esc_x"], meta.loc[esc, "esc_y"] = near.x.to_numpy(), near.y.to_numpy()
    sv = np.flatnonzero(er.etype.isin(["shop", "service"]))  # D36: postój po pracy tylko z zakupów i usług
    k = min(len(sv), round(P["chain_after_work_share"] * len(res)))
    stop = crng.choice(res, size=k, replace=False)
    moved = er.iloc[np.sort(sv[crng.choice(len(sv), size=k, replace=False)])]
    meta.loc[stop, "stop_x"], meta.loc[stop, "stop_y"] = moved.dst_x.to_numpy(), moved.dst_y.to_numpy()
    meta.loc[stop, "stop_type"] = moved.etype.to_numpy()
    er = er.drop(moved.index).reset_index(drop=True)
    for col, (a_col, b_col) in (("esc", ("home_link", "work_link")), ("stop", ("work_link_end", "home_link_end"))):
        idx = meta.index[meta[f"{col}_x"].notna()]
        if P["snap_mode"] == "nearest":
            meta.loc[idx, f"{col}_link"] = snap_links(meta[f"{col}_x"][idx], meta[f"{col}_y"][idx])
        else:  # link postoju = najkrótsza trasa swobodna z poprzedniej aktywności i do następnej (jak D29)
            meta.loc[idx, f"{col}_link"] = [min(D, key=lambda d: cost(a, d) + cost(d, b_)) for D, a, b_ in
                                            zip(cand_lists(meta[f"{col}_x"][idx], meta[f"{col}_y"][idx]), meta[a_col][idx], meta[b_col][idx])]

_tick("lancuchy")
# --- A1: plany dnia wszystkich mieszkańców (day_plans = "on", day_plans.py, własny seed) ---------------------------------------------
DAY = P.get("day_plans", "off") == "on"
if DAY:
    import day_plans

    _hp = {}  # D30: obwód -> (p, x, y, hid) as arrays, the same draws as c.iloc[r_.choice(...)] without pandas per call

    def _home_point(o, r_):
        if o not in _hp:
            c = homes_in(o)
            _hp[o] = ((c.area_m2 / c.area_m2.sum()).to_numpy(), c.pt.x.to_numpy(), c.pt.y.to_numpy(), c.hid.to_numpy()) if len(c) else None
        if _hp[o] is not None:
            p_, x_, y_, h_ = _hp[o]
            k_ = r_.choice(len(p_), p=p_)
            return x_[k_], y_[k_], h_[k_]
        x0, y0, x1, y1 = obwody[o].bounds
        while True:
            q = Point(r_.uniform(x0, x1), r_.uniform(y0, y1))
            if obwody[o].contains(q):
                return q.x, q.y, "random_point"

    D_AREA = P.get("day_dest_area", "off") == "on"  # D38: shop, visit, leisure and other non-work destinations of Lodz residents in the whole area, not only in Lodz
    dp_persons, dp_acts, dp_sch = day_plans.draw({**P, "errand_shops": "scenarios/lodz/osm/shops_area.csv"} if D_AREA else P, _home_point, work_b, gmina_city,
                                                 dest=area if D_AREA else None)
    DP_INFO, dp_persons.attrs = dict(dp_persons.attrs), {}  # D30: pandas deep-copies attrs (raking report) on every operation
    if P.get("day_ring", "off") == "on":  # D33: mieszkańcy gmin ŁOM poza Łodzią (ring_population.py), cele w całym obszarze sieci, praca w ringu
        RINGP = tuple(p_ for p_ in A["teryt_lom"] if not p_.startswith("1061"))
        _g10 = g10.set_index("uid").geometry
        _ro = pd.read_csv("scenarios/lodz/demand/population_ring.csv", usecols=["obwod"]).obwod.unique()
        ob_r = _g10.reindex(_ro)
        _m = ob_r.index[ob_r.isna()]
        ob_r[_m] = _g10.reindex([o // 10 for o in _m]).to_numpy()   # obwód bez geometrii: geometria rejonu (jak Łódź)
        assert ob_r.notna().all()
        _hr = gpd.sjoin(homes_b.set_geometry("pt")[["pt"]], gpd.GeoDataFrame(geometry=ob_r.rename_axis(None), crs=2180), predicate="within").groupby("index_right").groups
        ring_geom = gminy[gminy.index.str.startswith(RINGP)].union_all()
        work_r = _inside(b[b.work_any & ~b.work].set_geometry("pt"), ring_geom).reset_index(drop=True)
        _gj = gpd.sjoin(work_r.set_geometry("pt")[["pt"]], gpd.GeoDataFrame(dict(g=gminy.index.str[:6]), geometry=gminy.to_numpy(), crs=gminy.crs), predicate="within")
        work_r["g6"] = _gj.g[~_gj.index.duplicated()].reindex(work_r.index)   # D36: gmina miejsca pracy
        _hpr = {}

        def _home_ring(o, r_):
            if o not in _hpr:
                c = homes_b.loc[_hr[o]] if o in _hr else homes_b.iloc[:0]
                _hpr[o] = ((c.area_m2 / c.area_m2.sum()).to_numpy(), c.pt.x.to_numpy(), c.pt.y.to_numpy(), c.hid.to_numpy()) if len(c) else None
            if _hpr[o] is not None:
                p_, x_, y_, h_ = _hpr[o]
                k_ = r_.choice(len(p_), p=p_)
                return x_[k_], y_[k_], h_[k_]
            x0, y0, x1, y1 = ob_r[o].bounds   # własny generator r_ (nie globalny rng: reszta planów bez zmian)
            while True:
                q = Point(r_.uniform(x0, x1), r_.uniform(y0, y1))
                if ob_r[o].contains(q):
                    return q.x, q.y, "random_point"

        Pr = {**P, "day_ring": True, "day_pop": "scenarios/lodz/demand/population_ring.csv", "day_schools": "scenarios/lodz/demand/szkoly_ring.csv",
              "errand_shops": "scenarios/lodz/osm/shops_area.csv", "day_seed": P["day_seed"] + 1}   # D36: sklepy z całego obszaru, nie tylko z Łodzi
        rp_, ra_, _ = day_plans.draw(Pr, _home_ring, work_r, area)
        DP_INFO["ring"] = dict(osoby=len(rp_), budynki_pracy=len(work_r), p_out=rp_.attrs.get("p_out"))
        rp_.attrs = {}
        dp_persons, dp_acts = pd.concat([dp_persons, rp_], ignore_index=True), pd.concat([dp_acts, ra_], ignore_index=True)
        print(f"D33 ring: {len(rp_)} osób, {len(ra_)} aktywności, budynki pracy {len(work_r)}")
    xs, ys = dp_acts.x.to_numpy(), dp_acts.y.to_numpy()
    cl = cand_lists(xs, ys) if P["snap_mode"] == "route" else [[l] for l in snap_links(xs, ys)]
    # link aktywności: przy nodze autem kandydat zgodny z kierunkiem jazdy (iloczyn skalarny wektora linku z wektorem podróży), bez zawrotek; inaczej najbliższy
    lv = lambda l: np.array([nodes[lk[l][1]].x - nodes[lk[l][0]].x, nodes[lk[l][1]].y - nodes[lk[l][0]].y])
    dp_link, X, Y, MN, PID = [None] * len(dp_acts), xs, ys, dp_acts.mode_next.to_numpy(), dp_acts.person.to_numpy()
    for i, c in enumerate(cl):
        if len(c) > 1:
            v = np.zeros(2)
            if i > 0 and PID[i - 1] == PID[i] and MN[i - 1] == "car":
                d_ = np.array([X[i] - X[i - 1], Y[i] - Y[i - 1]]); v += d_ / (np.linalg.norm(d_) + 1e-9)
            if i + 1 < len(PID) and PID[i + 1] == PID[i] and MN[i] == "car":
                d_ = np.array([X[i + 1] - X[i], Y[i + 1] - Y[i]]); v += d_ / (np.linalg.norm(d_) + 1e-9)
            c = [max(c, key=lambda l: float(lv(l) @ v) / (np.linalg.norm(lv(l)) + 1e-9))] if v.any() else c[:1]
        dp_link[i] = c[0]
    dp_acts["link"] = dp_link

_tick("plany dnia")
# --- plans.xml.gz (bez tras; mtime=0, żeby sha256 był powtarzalny) ------------------------------------
if P["attributes"] == "on":  # D30: wiek, płeć, prawo jazdy, carAvail; osobny generator (attr_seed), reszta planów bez zmian
    from attributes import Attrs
    meta = meta.join(Attrs(P).agents(meta))
root = etree.Element("population")
for r in meta.itertuples():
    if DAY and r.kind == "resident":  # A1: zastąpiony planem dnia
        continue
    person = etree.SubElement(root, "person", id=r.person)
    attrs = etree.SubElement(person, "attributes")  # subpopulation wymagana przez TripAnalysis (SimWrapper)
    for name, val in (("subpopulation", "person"), ("kind", r.kind)):
        etree.SubElement(attrs, "attribute", name=name, **{"class": "java.lang.String"}).text = val
    if P["attributes"] == "on":
        etree.SubElement(attrs, "attribute", name="age", **{"class": "java.lang.Integer"}).text = str(r.age)
        for name, val in (("sex", r.sex), ("license", r.license), ("carAvail", r.carAvail)):
            etree.SubElement(attrs, "attribute", name=name, **{"class": "java.lang.String"}).text = val
    plan = etree.SubElement(person, "plan", selected="yes")
    home = dict(type="home", link=r.home_link, x=f"{r.home_x:.1f}", y=f"{r.home_y:.1f}")
    etree.SubElement(plan, "activity", **home, end_time=f"{r.start_s // 3600:02d}:{r.start_s // 60 % 60:02d}:{r.start_s % 60:02d}")
    etree.SubElement(plan, "leg", mode="car")
    if isinstance(getattr(r, "esc_link", None), str):  # D35: podwiezienie przed pracą
        etree.SubElement(plan, "activity", type="escort", link=r.esc_link, x=f"{r.esc_x:.1f}", y=f"{r.esc_y:.1f}", max_dur=P["chain_escort_dur"])
        etree.SubElement(plan, "leg", mode="car")
    etree.SubElement(plan, "activity", type="work", link=r.work_link, x=f"{r.work_x:.1f}", y=f"{r.work_y:.1f}", max_dur=P["work_max_dur"])
    if r.work_link_end != r.work_link:  # D31: osobny link odjazdu z pracy (aktywność 1 s, noga walk 0 m)
        etree.SubElement(plan, "leg", mode="walk")
        etree.SubElement(plan, "activity", type="work", link=r.work_link_end, x=f"{r.work_x:.1f}", y=f"{r.work_y:.1f}", max_dur="00:00:01")
    etree.SubElement(plan, "leg", mode="car")
    if isinstance(getattr(r, "stop_link", None), str):  # D35: zakupy lub usługi po pracy
        etree.SubElement(plan, "activity", type=r.stop_type, link=r.stop_link, x=f"{r.stop_x:.1f}", y=f"{r.stop_y:.1f}", max_dur=P["errand_dur"])
        etree.SubElement(plan, "leg", mode="car")
    etree.SubElement(plan, "activity", **{**home, "link": r.home_link_end})
for sub, df in (("tlo", bg), ("ciezkie", hv)):  # D19/K2-2, D20: jedna podróż tlo_start -> tlo_end
    for r in df.itertuples():
        person = etree.SubElement(root, "person", id=r.person)
        attrs = etree.SubElement(person, "attributes")
        for name, val in (("subpopulation", sub), ("kind", sub)):
            etree.SubElement(attrs, "attribute", name=name, **{"class": "java.lang.String"}).text = val
        plan = etree.SubElement(person, "plan", selected="yes")
        etree.SubElement(plan, "activity", type="tlo_start", link=r.o_link, x=f"{r.o_x:.1f}", y=f"{r.o_y:.1f}",
                         end_time=f"{r.start_s // 3600:02d}:{r.start_s // 60 % 60:02d}:{r.start_s % 60:02d}")
        etree.SubElement(plan, "leg", mode="car")
        etree.SubElement(plan, "activity", type="tlo_end", link=r.d_link, x=f"{r.d_x:.1f}", y=f"{r.d_y:.1f}")
for r in (er.iloc[:0] if DAY else er).itertuples():  # D32 (przy day_plans = on zastąpione planem dnia): kierowca jedzie autem z domu do sklepu lub punktu usługowego i wraca
    person = etree.SubElement(root, "person", id=r.person)
    attrs = etree.SubElement(person, "attributes")
    for name, val in (("subpopulation", "person"), ("kind", "errand")):
        etree.SubElement(attrs, "attribute", name=name, **{"class": "java.lang.String"}).text = val
    etree.SubElement(attrs, "attribute", name="age", **{"class": "java.lang.Integer"}).text = str(r.age)
    for name, val in (("sex", r.sex), ("license", r.license), ("carAvail", r.carAvail)):
        etree.SubElement(attrs, "attribute", name=name, **{"class": "java.lang.String"}).text = val
    plan = etree.SubElement(person, "plan", selected="yes")
    home = dict(type="home", x=f"{r.home_x:.1f}", y=f"{r.home_y:.1f}")
    etree.SubElement(plan, "activity", **home, link=r.home_link, end_time=f"{r.start_s // 3600:02d}:{r.start_s // 60 % 60:02d}:{r.start_s % 60:02d}")
    etree.SubElement(plan, "leg", mode="car")
    etree.SubElement(plan, "activity", type=r.etype, link=r.dst_link, x=f"{r.dst_x:.1f}", y=f"{r.dst_y:.1f}",
                     max_dur=r.dur if isinstance(getattr(r, "dur", None), str) else P["errand_dur"])  # D36: czas wg typu
    etree.SubElement(plan, "leg", mode="car")
    etree.SubElement(plan, "activity", **home, link=r.home_link_end)
if DAY:  # A1: plany dnia mieszkańców (osoby, aktywności z linkami, nogi z trybem); godziny jako end_time
    hhmmss = lambda v: f"{int(v) // 3600:02d}:{int(v) // 60 % 60:02d}:{int(v) % 60:02d}"
    pr = dp_persons.set_index("person")[["age", "sex", "license", "carAvail"]].to_dict("index")
    # D30: numpy slices per person instead of groupby + .loc (acts of a person are contiguous, in groupby(sort=False) order)
    C = {c: dp_acts[c].to_numpy() for c in ("person", "type", "link", "x", "y", "end_s", "mode_next")}
    _pid = C["person"]
    _st = np.flatnonzero(np.r_[True, _pid[1:] != _pid[:-1]])
    assert len(_st) == len(set(_pid)), "acts of a person are not contiguous"
    for s0, s1 in zip(_st, np.r_[_st[1:], len(_pid)]):
        pid = _pid[s0]; a = pr[pid]
        person = etree.SubElement(root, "person", id="d" + pid)
        attrs = etree.SubElement(person, "attributes")
        for name, val, cls in (("subpopulation", "person", "String"), ("kind", "resident", "String"), ("age", str(int(a["age"])), "Integer"), ("sex", a["sex"], "String"),
                               ("license", "yes" if a["license"] else "no", "String"), ("carAvail", a["carAvail"], "String"), ("dayplan", "1", "String")):
            etree.SubElement(attrs, "attribute", name=name, **{"class": "java.lang." + cls}).text = val
        plan = etree.SubElement(person, "plan", selected="yes")
        for q in range(s0, s1):
            kw = dict(type=C["type"][q], link=C["link"][q], x=f"{C['x'][q]:.1f}", y=f"{C['y'][q]:.1f}")
            if q < s1 - 1:
                kw["end_time"] = hhmmss(C["end_s"][q])
            etree.SubElement(plan, "activity", **kw)
            if q < s1 - 1:
                etree.SubElement(plan, "leg", mode=C["mode_next"][q])
if len(hv):  # D20: pojazdy z pliku (qsim.vehiclesSource=fromVehiclesData): osobowy pce 1, ciężarowy heavy_pce i 80 km/h
    for person in root:
        etree.SubElement(person[0], "attribute", name="vehicles", **{"class": "org.matsim.vehicles.PersonVehicles"}).text =             '{"car":"%s"}' % person.get("id")
_tick("drzewo xml")
xml = etree.tostring(root, xml_declaration=True, encoding="utf-8", pretty_print=True,
                     doctype='<!DOCTYPE population SYSTEM "http://www.matsim.org/files/dtd/population_v6.dtd">')
with open(OUT, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as gz:
    gz.write(xml)
_tick("gzip")
stem = OUT.name.removesuffix(".xml.gz")
meta.to_csv(OUT.with_name(stem + "_meta.csv"), index=False)
strata.to_csv(OUT.with_name(stem + "_strata.csv"), index=False)
bg.to_csv(OUT.with_name(stem + "_tlo.csv"), index=False)
if DAY:
    dp_persons.to_csv(OUT.with_name(stem + "_dayplans_persons.csv"), index=False)
    dp_acts.to_csv(OUT.with_name(stem + "_dayplans_acts.csv"), index=False)
    dp_sch.to_csv(OUT.with_name(stem + "_dayplans_schools.csv"), index=False)
    OUT.with_name(stem + "_dayplans_raking.json").write_text(json.dumps(DP_INFO["raking"] | dict(uczniowie=DP_INFO["uczniowie"]), indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
if len(er):
    er.to_csv(OUT.with_name(stem + "_errands.csv"), index=False)
if len(hv):
    hv.to_csv(OUT.with_name(stem + "_ciezkie.csv"), index=False)
    NS = "http://www.matsim.org/files/dtd"
    vd = etree.Element("vehicleDefinitions", nsmap={None: NS, "xsi": "http://www.w3.org/2001/XMLSchema-instance"})
    vd.set("{http://www.w3.org/2001/XMLSchema-instance}schemaLocation", f"{NS} {NS}/vehicleDefinitions_v2.0.xsd")
    for tid, length, vmax, pce in (("car", 7.5, None, 1.0), ("ciezki", 15.0, 80 / 3.6, P["heavy_pce"])):
        vt = etree.SubElement(vd, "vehicleType", id=tid)
        etree.SubElement(vt, "capacity", seats="1", standingRoomInPersons="0")
        etree.SubElement(vt, "length", meter=str(length))
        etree.SubElement(vt, "width", meter="2.5" if tid == "ciezki" else "1.0")
        if vmax:
            etree.SubElement(vt, "maximumVelocity", meterPerSecond=f"{vmax:.4f}")
        etree.SubElement(vt, "passengerCarEquivalents", pce=str(pce))
        etree.SubElement(vt, "networkMode", networkMode="car")
    heavy_ids = set(hv.person)
    for person in root:
        etree.SubElement(vd, "vehicle", id=person.get("id"), type="ciezki" if person.get("id") in heavy_ids else "car")
    with open(OUT.with_name(stem + "_vehicles.xml.gz"), "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as gz:
        gz.write(etree.tostring(vd, xml_declaration=True, encoding="utf-8", pretty_print=True))
_tick("zapis xml")
print(f"{OUT}: {len(meta)} osób (cel {target}); budynki mieszk. {len(homes_b)}, pracy {len(work_b)}, "
      f"linki wjazdowe {len(entry)}, wyjazdowe {len(exits)}; wg rodzaju {meta.kind.value_counts().to_dict()}; odcięte gminy > {P['max_border_km']} km: {int(strata.excluded.sum())} "
      f"({strata.n[strata.excluded].sum():.0f} os. w 100%); jobs_total {P["jobs_total"]}; tło {len(bg)}; ciężkie {len(hv)} (pce {P.get("heavy_pce")}); źródła domów: {meta.home_src.str.split('_').str[0].value_counts().to_dict()}")
