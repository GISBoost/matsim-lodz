"""L4: pomiary natężeń Łodzi na linkach sieci i podział dopasowanie/walidacja (D5).

Wejścia: scenarios/lodz/validation/gpr_linki.csv (g5_gpr.py), data/raw/halas/smh2022_lodz_czesc_opisowa.pdf (tab. 3 i 18),
data/raw/halas/smh2022_punkty_drogi.json (punkty P01..P30 = PD1..PD30), data/raw/halas/akustyczna2018_drogi.json (warstwa 33),
OSM PBF (nazwy dróg po origid linku), scenarios/lodz/network.xml.gz.
Wyjścia (scenarios/lodz/validation/):
  liczniki_linki.csv   GPR + SMH tab. 18 w formacie gpr_linki.csv (wejście background_od.py, g5_baseline.py), kolumna fit (D5: 2/3 punktów)
  walidacja_tab3.csv   79 ulic SMH tab. 3: SDR i przekroje (linki) ulicy w Łodzi
  walidacja_2018.csv   przekroje na odcinkach warstwy 33 (2018): SDR szacowane i linki przekroju
  reports/L4_pomiary/pomiary.json, pomiary.png
Przekrój (transekt): odcinek prostopadły do drogi przez punkt, połowa długości HALF m; liczą się linki typów MAJOR, które go przecinają
i są równoległe (±PAR stopni, oba kierunki). Natężenie przekroju = suma obu kierunków. Linki MATSim to cięciwy między węzłami
(Kutno ERRORS 23), więc na łukach przekrój może nie trafić w link: takie punkty są raportowane, nie zgadywane.
SMH tab. 18 -> liczniki: lekkie = kat. 1 + 4a + 4b (dostawcze ≤ 3,5 t są w kat. 1), ciężkie = kat. 2 + 3; doba = dzień 6–22 + noc 22–6;
kierunek: 0,5 na kierunek, gdy przekrój ma oba kierunki, 1,0 gdy jeden (ZAŁOŻENIE jak DW w Kutnie). Pomiar 24 h, maj 2022,
traktowany jak dzień roboczy (ZAŁOŻENIE).
Mapa 2018: SDR = 12·(LD+CD) + 4·(LE+CE) + 8·(LN+CN) (ZAŁOŻENIE: poj./h w porze, docs/research/mapa_akustyczna_2018.md).
Użycie: uv run python -W ignore pipeline/pomiary_lodz.py
"""
import json
import math
import os
import tomllib
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import osmium
import pandas as pd
import pymupdf
from pyproj import Transformer
from shapely import STRtree
from shapely.geometry import LineString, Point

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from g5_gpr import links, STRUCT

plt.style.use("dark_background")
CFG = tomllib.loads(Path("config/lodz.toml").read_text(encoding="utf-8"))
C = CFG["counts"]
VAL = Path("scenarios/lodz/validation")
REP = Path("reports/L4_pomiary")
REP.mkdir(parents=True, exist_ok=True)
HALF, PAR = C["transect_half_m"], C["parallel_deg"]
MAJOR = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "motorway_link", "trunk_link", "primary_link",
         "secondary_link", "tertiary_link"}
RANK = {"motorway": 7, "trunk": 6, "primary": 5, "secondary": 4, "tertiary": 3, "unclassified": 2}
tr = Transformer.from_crs(2177, 2180, always_xy=True)  # Esri JSON: x = easting PL-2000 strefa 6, y = northing
city = gpd.read_file("scenarios/lodz/area/gmina.geojson").geometry.iloc[0]

g = links()
want = set(g.origid.dropna().astype(str))


class Names(osmium.SimpleHandler):
    """Nazwa i oneway dróg OSM po origid linku (jedno czytanie PBF dla przekrojów SMH i tab. 3)."""

    def __init__(self):
        super().__init__()
        self.n, self.ow = {}, {}

    def way(self, w):
        if str(w.id) in want:
            if "name" in w.tags:
                self.n[str(w.id)] = w.tags["name"]
            self.ow[str(w.id)] = w.tags.get("oneway", "")


h = Names()
h.apply_file("data/raw/osm/lodzkie-261015.osm.pbf")
ONEWAY = h.ow
g = g[g.hw.isin(MAJOR)].reset_index(drop=True)
tree = STRtree(list(g.geometry))
ORIG = dict(zip(g.link, g.origid.astype(str)))


TIE_M = 5.0  # audyt L8 runda 4: współrzędne punktów SMH w PDF i w JSON różnią się do 5,3 m, więc różnica odległości <= 5 m to remis


def rank_key(r, pt):
    """Klasa drogi, potem zwykły link przed łącznicą (*_link), potem bliższy. Audyt: PD12 dostał łącznicę primary_link zamiast jezdni DK14."""
    return (RANK.get(r.hw.replace("_link", ""), 1), not r.hw.endswith("_link"), -r.geometry.distance(pt))


def snap(x, y):
    """Link główny, na którego osi stoi przekrój punktu: najbliższy, a przy remisie (<= TIE_M) wyższej klasy (PD2: Łupkowa 16 m, Strykowska DK14 17 m)."""
    pt = Point(x, y)
    j = tree.query_nearest(pt)[0]
    cand = tree.query(pt, predicate="dwithin", distance=g.geometry.iloc[j].distance(pt) + TIE_M)
    i = max(cand, key=lambda k: rank_key(g.iloc[k], pt))
    return i, float(g.geometry.iloc[i].distance(pt))


def transect(x, y, bearing, half=None):
    """Linki przecinające przekrój: dict kierunek (+1 zgodny z bearing, -1 przeciwny) -> link najwyższej klasy, potem najbliższy."""
    b = math.radians(bearing + 90)
    dx, dy = math.sin(b) * (half or HALF), math.cos(b) * (half or HALF)
    line = LineString([(x - dx, y - dy), (x + dx, y + dy)])
    out = {}
    for i in tree.query(line, predicate="intersects"):
        r = g.iloc[i]
        d = (r.bearing - bearing + 180) % 360 - 180
        if abs(d) <= PAR:
            s = 1
        elif abs(d) >= 180 - PAR:
            s = -1
        else:
            continue
        key = rank_key(r, Point(x, y))
        if s not in out or key > out[s][0]:
            out[s] = (key, r.link)
    return {s: v[1] for s, v in out.items()}


# --- 1. SMH 2022 tab. 18 (30 punktów) i tab. 3 (79 ulic) z PDF ------------------------------------------------
pdf = pymupdf.open("data/raw/halas/smh2022_lodz_czesc_opisowa.pdf")
t18, t3 = [], []
for page in pdf:
    for t in page.find_tables().tables:
        rows = t.extract()
        head = " ".join(str(c) for r in rows[:3] for c in r if c)
        if "Kat 4b" in head:
            for r in rows:
                if r[1] and str(r[1]).startswith("PD"):
                    v = [int(str(c).replace(" ", "")) for c in r[2:12]]
                    t18.append(dict(pkt=r[1], d1=v[0], d2=v[1], d3=v[2], d4a=v[3], d4b=v[4], n1=v[5], n2=v[6], n3=v[7], n4a=v[8], n4b=v[9]))
        elif "Nazwa ulicy" in head and "poj./doba" in head:  # tab. 3 (inne tabele z „Nazwa ulicy” to działania programu)
            for r in rows:
                if r[0] and str(r[0]).rstrip(".").isdigit():
                    t3.append(dict(lp=int(str(r[0]).rstrip(".")), ulica=str(r[1]).replace("\n", " ").strip(), sdr=int(str(r[2]).replace(" ", ""))))
t18, t3 = pd.DataFrame(t18), pd.DataFrame(t3).drop_duplicates("lp")
assert len(t18) == 30 and len(t3) == 79, (len(t18), len(t3))
t18["lekkie"] = t18[["d1", "d4a", "d4b", "n1", "n4a", "n4b"]].sum(axis=1)
t18["ciezkie"] = t18[["d2", "d3", "n2", "n3"]].sum(axis=1)

pts = json.loads(Path("data/raw/halas/smh2022_punkty_drogi.json").read_text(encoding="utf-8"))["features"]
xy = {}
for f in pts:
    n = int(f["attributes"]["PKT_NAME"][1:])
    xy[f"PD{n}"] = tr.transform(f["geometry"]["x"], f["geometry"]["y"])
t18["x"], t18["y"] = [xy[p][0] for p in t18.pkt], [xy[p][1] for p in t18.pkt]

smh_rows, smh_info = [], []
for r in t18.itertuples():
    # przekrój przez punkt linku wybranego przez snap (punkt pomiaru stoi przy elewacji, do kilkudziesięciu m od osi)
    i, dist = snap(r.x, r.y)
    br = float(g.bearing.iloc[i])
    p = g.geometry.iloc[i].interpolate(g.geometry.iloc[i].project(Point(r.x, r.y)))
    ls = transect(p.x, p.y, br)
    if len(ls) == 1:  # druga jezdnia dalej niż HALF (PD18 Retkińska: 81 m): przekrój 2 × HALF
        ls = transect(p.x, p.y, br, 2 * HALF)
    smh_info.append(dict(pkt=r.pkt, dist_m=round(dist, 1), links=len(ls)))
    # pomiar SMH obejmuje oba kierunki: 0,5 na kierunek. Jedyny znaleziony link z oneway=yes w OSM (druga jezdnia nie istnieje w promieniu
    # 2 * HALF, PD18 Retkińska) niesie cały pomiar (audyt L8 runda 4); bez oneway i bez drugiego kierunku zostaje 0,5 (ZAŁOŻENIE)
    share = 1.0 if len(ls) == 1 and ONEWAY.get(ORIG[next(iter(ls.values()))], "") in ("yes", "1", "true") else 0.5
    for s, l in ls.items():
        row = dict(nr=r.pkt, klasa="SMH", strona="P", link=l, droga=f"SMH {r.pkt}", udzial_kier=share, E=round(r.x), N=round(r.y),
                   sdr=r.lekkie + r.ciezkie, sdrdr=r.lekkie + r.ciezkie)
        for c in STRUCT:
            row[c + "_dr"] = 0.0
            row[c] = 0.0
        row["osobowe_dr"] = row["osobowe"] = float(r.lekkie)       # kat. 1 + 4a + 4b (z dostawczymi ≤ 3,5 t)
        row["ciez_bez_przycz_dr"] = row["ciez_bez_przycz"] = float(r.ciezkie)  # kat. 2 + 3
        row["lekkie_osob_dr"] = row["lekkie_osob"] = float(r.lekkie)
        smh_rows.append(row)
smh = pd.DataFrame(smh_rows)

# --- 2. GPR + SMH: jeden plik liczników, podział dopasowanie/walidacja (D5) ------------------------------------
gpr = pd.read_csv(VAL / "gpr_linki.csv", dtype={"nr": str, "link": str}).drop_duplicates(["nr", "link"])  # audyt: 91858 miał punkty P i L w tym samym miejscu (4 wiersze, cel x2)
cnt = pd.concat([gpr, smh], ignore_index=True)
cnt["nr"] = cnt.nr.astype(str)
rng = np.random.default_rng(C["split_seed"])
fit = {}
for kl, grp in cnt.groupby(cnt.klasa.where(cnt.klasa == "SMH", "GPR")):
    nrs = sorted(grp.nr.unique())
    val = set(rng.choice(nrs, size=round(len(nrs) * C["validation_share"]), replace=False))
    fit.update({n: n not in val for n in nrs})
cnt["fit"] = cnt.nr.map(fit)
assert not cnt.duplicated(["nr", "link"]).any(), "duplikaty (nr, link) w licznikach (audyt L8 r.4: 91858)"
cnt.to_csv(VAL / "liczniki_linki.csv", index=False, lineterminator="\n")

# --- 3. nazwy dróg z OSM (po origid) -> tab. 3 -------------------------------------------------------------------
g["name"] = g.origid.astype(str).map(h.n)
gc = g[g.geometry.centroid.within(city)]
norm = lambda s: " ".join(w for w in str(s).lower().replace("aleja", "").replace("al.", "").split())
t3_rows = []
for r in t3.itertuples():
    # dopasowanie nazw (bez „aleja”): to samo ostatnie słowo i słowa jednej nazwy zawarte w drugiej
    tab = norm(r.ulica).split()
    m = gc[gc.name.map(lambda n: isinstance(n, str) and norm(n).split()[-1:] == tab[-1:]
                       and (set(norm(n).split()) <= set(tab) or set(tab) <= set(norm(n).split())))]
    secs = []
    for l in m.itertuples():
        mid = l.geometry.interpolate(0.5, normalized=True)
        ls = transect(mid.x, mid.y, l.bearing)
        if ls:
            secs.append(" ".join(sorted(ls.values())))
    t3_rows.append(dict(lp=r.lp, ulica=r.ulica, sdr=r.sdr, osm_names="|".join(sorted(set(m.name))), sections=";".join(sorted(set(secs)))))
t3v = pd.DataFrame(t3_rows)
t3v.to_csv(VAL / "walidacja_tab3.csv", index=False, lineterminator="\n")

# --- 4. mapa 2018 (warstwa 33) -> przekroje ---------------------------------------------------------------------
L33 = json.loads(Path("data/raw/halas/akustyczna2018_drogi.json").read_text(encoding="utf-8"))["features"]
segs = []
for f in L33:
    a = f["attributes"]
    for path in f["geometry"]["paths"]:
        xs, ys = tr.transform([p[0] for p in path], [p[1] for p in path])
        line = LineString(zip(xs, ys))
        if line.length < 30:
            continue
        sdr = 12 * (a["LD"] + a["CD"]) + 4 * (a["LE"] + a["CE"]) + 8 * (a["LN"] + a["CN"])
        heavy = 12 * a["CD"] + 4 * a["CE"] + 8 * a["CN"]
        segs.append(dict(oid=a["OBJECTID"], geometry=line, sdr=sdr, heavy=heavy))
segs = gpd.GeoDataFrame(segs, crs=2180)
stree = STRtree(list(segs.geometry))


def crossings(line, bearing, geoms, idx):
    """Geometrie równoległe do bearing (modulo 180, tolerancja PAR) przecięte przekrojem: [(indeks, położenie na przekroju [m])].
    Kierunek liczony lokalnie (10 m wokół przecięcia), bo linie 2018 bywają łukami."""
    out = []
    for i in idx:
        geo = geoms[i]
        p = line.intersection(geo)
        if p.is_empty:
            continue
        p = p.representative_point() if p.geom_type != "Point" else p
        t = geo.project(p)
        u, w = geo.interpolate(max(t - 5, 0)), geo.interpolate(min(t + 5, geo.length))
        d = (math.degrees(math.atan2(w.x - u.x, w.y - u.y)) - bearing) % 180
        if min(d, 180 - d) <= PAR:
            out.append((int(i), line.project(p)))
    return out


# Wersja 2 (2026-12-12, ERRORS 9): obserwacja i model opisują te same jezdnie. Obserwacja = linie 2018 równoległe do drogi
# (wersja 1 doliczała ulice poprzeczne), model = wszystkie linki równoległe leżące <= MATCH m od którejś z tych linii (wersja 1:
# najwyżej jeden link na kierunek). Linia 2018 bez linku w tej odległości = jezdni nie ma w sieci, przekrój odrzucony (links = "").
MATCH = 15.0  # ZAŁOŻENIE: przesunięcie osi jezdni 2018 względem OSM; czułość 10/25 m w reports/L8_kalibracja/l8_runda3.md
MATCH = float(os.environ.get("MATCH_2018", MATCH))
lgeo, sgeo = list(g.geometry), list(segs.geometry)
v18 = []
for s in segs.itertuples():
    mid = s.geometry.interpolate(0.5, normalized=True)
    a_, b_ = s.geometry.interpolate(0.45, normalized=True), s.geometry.interpolate(0.55, normalized=True)
    br = math.degrees(math.atan2(b_.x - a_.x, b_.y - a_.y)) % 360
    b = math.radians(br + 90)
    tl = LineString([(mid.x - math.sin(b) * HALF, mid.y - math.cos(b) * HALF), (mid.x + math.sin(b) * HALF, mid.y + math.cos(b) * HALF)])
    ob = crossings(tl, br, sgeo, stree.query(tl, predicate="intersects"))
    ls = crossings(tl, br, lgeo, tree.query(tl, predicate="intersects"))
    ok = bool(ob) and all(any(abs(p - q) <= MATCH for _, q in ls) for _, p in ob)
    keep = sorted({g.link.iloc[i] for i, q in ls if any(abs(p - q) <= MATCH for _, p in ob)}) if ok else []
    obs = segs.iloc[[i for i, _ in ob]]
    v18.append(dict(oid=s.oid, x=round(mid.x), y=round(mid.y), sdr_line=s.sdr, sdr=float(obs.sdr.sum()), heavy=float(obs.heavy.sum()),
                    lines=len(obs), links=" ".join(keep), in_city=bool(city.contains(mid))))
v18 = pd.DataFrame(v18)
v18.to_csv(VAL / "walidacja_2018.csv", index=False, lineterminator="\n")

# --- 5. jednostki 2018: przekrój 2018 przy punktach GPR i SMH (ta sama lokalizacja) -----------------------------
gp = pd.read_csv(VAL / "gpr_punkty.csv", dtype={"nr": str}).drop_duplicates("nr")
v18g = gpd.GeoDataFrame(v18, geometry=gpd.points_from_xy(v18.x, v18.y), crs=2180)
chk = []
for src, df, xc, yc, val in (("GPR", gp, "E", "N", "sdr"), ("SMH", t18.assign(sdr=t18.lekkie + t18.ciezkie), "x", "y", "sdr")):
    for r in df.itertuples():
        d = v18g.distance(Point(getattr(r, xc), getattr(r, yc)))
        if d.min() <= 100 and getattr(r, val) > 0:
            chk.append(dict(src=src, nr=getattr(r, "nr", getattr(r, "pkt", None)), obs=float(getattr(r, val)), sdr2018=float(v18.sdr[d.idxmin()])))
chk = pd.DataFrame(chk)
chk["ratio"] = chk.sdr2018 / chk.obs

rep = {
    "gpr_sections": int(gpr.nr.nunique()), "gpr_link_rows": len(gpr),
    "smh_points": len(t18), "smh_points_with_links": int((pd.DataFrame(smh_info).links > 0).sum()),
    "smh_points_no_link": pd.DataFrame(smh_info).query("links == 0").pkt.tolist(),
    "smh_points_one_direction": pd.DataFrame(smh_info).query("links == 1").pkt.tolist(),
    "smh_lekkie_doba": {"median": float(t18.lekkie.median()), "max": int(t18.lekkie.max())},
    "fit_sections": int(cnt[cnt.fit].nr.nunique()), "validation_sections": int(cnt[~cnt.fit].nr.nunique()),
    "validation_nr": sorted(cnt[~cnt.fit].nr.unique().tolist()),
    "tab3_streets": len(t3v), "tab3_streets_with_sections": int((t3v.sections != "").sum()),
    "tab3_streets_without_osm_match": t3v[t3v.osm_names == ""].ulica.tolist(),
    "map2018_segments": len(segs), "map2018_transects_with_links": int((v18.links != "").sum()),
    "map2018_units_check": {"n": len(chk), "ratio_median_2018_to_measured": round(float(chk.ratio.median()), 3) if len(chk) else None,
                            "ratio_iqr": [round(float(chk.ratio.quantile(q)), 3) for q in (0.25, 0.75)] if len(chk) else None,
                            "by_source": chk.groupby("src").ratio.median().round(3).to_dict() if len(chk) else {}},
}
(REP / "pomiary.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")

fig, ax = plt.subplots(figsize=(11, 10))
gpd.GeoSeries([city]).boundary.plot(ax=ax, color="0.5", lw=0.8)
segs.plot(ax=ax, column="sdr", cmap="viridis", lw=0.7, vmin=0, vmax=40000, legend=True,
          legend_kwds={"shrink": 0.5, "label": "mapa 2018: SDR szacowane na linię [poj./dobę]"})
for kl, mk in (("GPR", "s"), ("SMH", "^")):
    q = cnt[(cnt.klasa == "SMH") == (kl == "SMH")].drop_duplicates("nr")
    if kl == "GPR":
        q = q.merge(gp[["nr", "E", "N"]], on="nr", how="left", suffixes=("_x", ""))
    for f_, col, lab in ((True, "#3ddc97", "dopasowanie"), (False, "#f18f01", "walidacja")):
        z = q[q.fit == f_]
        ax.scatter(z.E, z.N, marker=mk, s=45, color=col, edgecolor="k", lw=0.4, zorder=5, label=f"{kl}: {lab} ({len(z)})")
ax.legend(fontsize=8, loc="lower left")
ax.set_aspect("equal")
ax.set_title(f"L4 pomiary Łodzi: GPR 2025 {rep['gpr_sections']} odcinków, SMH 2022 {rep['smh_points']} punktów, "
             f"mapa 2018 {rep['map2018_segments']} odcinków", fontsize=10)
b = city.buffer(8000).bounds
ax.set_xlim(b[0], b[2]); ax.set_ylim(b[1], b[3])
fig.text(0.01, 0.005, "Jak czytać: linie = dane wejściowe Mapy akustycznej 2018 (kolor = SDR szacowane 12·(LD+CD)+4·(LE+CE)+8·(LN+CN), tylko walidacja); "
         "kwadraty = punkty GPR 2025, trójkąty = punkty pomiarowe SMH 2022 (tab. 18); zielone = dopasowanie macierzy tła, pomarańczowe = walidacja (D5, 1/3 losowo). "
         "Szara linia = granica Łodzi. Źródła: GDDKiA GPR 2025, SMH 2022 Łódź (LEMITOR), mapa.lodz.pl WOSIR. Skrypt: pipeline/pomiary_lodz.py", fontsize=7, wrap=True)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(REP / "pomiary.png", dpi=130)
print(json.dumps(rep, indent=1, ensure_ascii=False))
