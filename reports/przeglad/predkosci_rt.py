"""Przegląd 2026-12-15, ryzyko 5: czy model ma korki tam i wtedy, kiedy zwalniają autobusy ZDiT.
Pomiar: zrealizowane przejazdy autobusów między przystankami (easy-GTFS-RT, tabela tidy, wtorek 2026-12-08, seg_status = ok).
Model: średni czas przejazdu linków przez auta w danej godzinie wjazdu (eventy przebiegu kontrolnego C3 berlin7, seed 4711).
Odcinek przystanek–przystanek ~ prosta (droga po kształcie / prosta < 1,15), linki auta wzdłuż niej (3 punkty ≤ 15 m, kierunek ≤ 35°, pokrycie ≥ 70%).
Indeks = czas w godzinie / czas w godzinie odniesienia 20–21 (ten sam odcinek, ta sama metoda), więc postoje autobusu na przystankach się skracają.
  uv run python -I reports/przeglad/predkosci_rt.py <tidy.csv.gz> <gtfs.zip> <output_events.xml.zst>"""
import io, json, re, sys, textwrap, zipfile, gzip
from collections import defaultdict
import numpy as np, pandas as pd, zstandard
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from lxml import etree
from pyproj import Transformer
from shapely import STRtree
from shapely.geometry import LineString

TIDY, GTFS, EV = sys.argv[1:4]
OUT = "reports/przeglad/"
z = zipfile.ZipFile(GTFS)
rd = lambda n: pd.read_csv(io.BytesIO(z.read(n)), encoding="utf-8-sig", dtype=str)
bus_routes = set(rd("routes.txt").query("route_type == '3'").route_id)
st = rd("stops.txt"); tr = Transformer.from_crs(4326, 2180, always_xy=True)
st["x"], st["y"] = tr.transform(st.stop_lon.astype(float).values, st.stop_lat.astype(float).values)
XY = st.set_index("stop_id")[["x", "y"]]
t = pd.read_csv(TIDY, low_memory=False, dtype={"stop_id": str, "from_stop_id": str, "route_id": str})
t = t[(t.seg_status == "ok") & t.route_id.isin(bus_routes) & t.from_stop_id.isin(XY.index) & t.stop_id.isin(XY.index)].copy()
t["h"] = pd.to_datetime(t.obs_local.str[:19]).dt.hour
pairs = t.groupby(["from_stop_id", "stop_id"]).seg_dist_m.median().reset_index()
a, b = XY.loc[pairs.from_stop_id].values, XY.loc[pairs.stop_id].values
pairs["eu"] = np.hypot(*(b - a).T)
pairs = pairs[(pairs.eu > 150) & (pairs.seg_dist_m / pairs.eu < 1.15)].reset_index(drop=True)

with gzip.open("scenarios/lodz/network.xml.gz", "rb") as f:
    root = etree.parse(f).getroot()
nodes = {n.get("id"): (float(n.get("x")), float(n.get("y"))) for n in root.iter("node")}
L = [(l.get("id"), LineString([nodes[l.get("from")], nodes[l.get("to")]]), float(l.get("length")) / float(l.get("freespeed")))
     for l in root.iter("link") if "car" in l.get("modes", "").split(",") and l.get("from") != l.get("to")]
tree = STRtree([g.interpolate(.5, normalized=True) for _, g, _ in L])
ang = lambda g: np.degrees(np.arctan2(g.coords[-1][1] - g.coords[0][1], g.coords[-1][0] - g.coords[0][0]))
seg_links = {}
for i, p in pairs.iterrows():
    s = LineString([XY.loc[p.from_stop_id], XY.loc[p.stop_id]]); hs = ang(s); ls = []
    for j in tree.query(s, predicate="dwithin", distance=15):
        lid, g, _ = L[j]
        if g.length > 0 and all(s.distance(g.interpolate(f, normalized=True)) <= 15 for f in (.25, .5, .75)) and abs((ang(g) - hs + 180) % 360 - 180) <= 35:
            ls.append(j)
    if ls and sum(L[j][1].length for j in ls) >= .7 * s.length:
        seg_links[i] = ls
need = {L[j][0] for v in seg_links.values() for j in v}
print("bus pairs", len(pairs), "matched", len(seg_links), "links", len(need))

# model: link traversal time per hour of entry (cars only: residents dp, commuters c/o, background t, heavy h)
tt, ent = defaultdict(lambda: [0.0, 0]), {}
pat = re.compile(r'time="([\d.]+)" type="(entered|left) link" link="([^"]+)" vehicle="([^"]+)"')
lv = re.compile(r' link="([^"]+)" vehicle="([^"]+)"')
with zstandard.ZstdDecompressor().stream_reader(open(EV, "rb")) as f:
    for line in io.TextIOWrapper(f, encoding="utf-8"):
        if "leaves traffic" in line:  # trip ends on the link: drop the entry, else a later departure from this link pairs with it
            if (q := lv.search(line)):
                ent.pop((q[1], q[2]), None)
            continue
        m = pat.search(line)
        if not m or m[3] not in need or m[4].startswith("pt"):
            continue
        if m[2] == "entered":
            ent[(m[3], m[4])] = float(m[1])
        elif (k := (m[3], m[4])) in ent:
            t0 = ent.pop(k); c = tt[(m[3], int(t0 // 3600))]; c[0] += float(m[1]) - t0; c[1] += 1
H = range(6, 22)
rows = []
for i, ls in seg_links.items():
    p = pairs.loc[i]; q = t[(t.from_stop_id == p.from_stop_id) & (t.stop_id == p.stop_id)]
    bus = q.groupby("h").seg_time_s.median()
    for h in H:
        mod = sum((tt[(L[j][0], h)][0] / tt[(L[j][0], h)][1]) if tt[(L[j][0], h)][1] else L[j][2] for j in ls)
        rows.append(dict(pair=i, h=h, bus=bus.get(h, np.nan), n_bus=int((q.h == h).sum()), model=mod, free=sum(L[j][2] for j in ls), km=p.eu / 1000))
r = pd.DataFrame(rows)
ref = r[r.h.isin([20, 21])].groupby("pair")[["bus", "model"]].mean()
r = r.join(ref, on="pair", rsuffix="_ref")
r["ib"], r["im"] = r.bus / r.bus_ref, r.model / r.model_ref
ok = r.dropna(subset=["ib"])
prof = ok.groupby("h").agg(bus=("ib", "median"), model=("im", "median"), n=("pair", "nunique"))
pk = ok[ok.h.isin([7, 8, 15, 16])].groupby("pair")[["ib", "im"]].mean().dropna()
res = dict(pairs_matched=len(seg_links), links=len(need), pairs_with_ref=int(ref.bus.notna().sum()),
           profile=prof.round(3).reset_index().to_dict("records"),
           peak_index=dict(bus_median=round(float(pk.ib.median()), 3), model_median=round(float(pk.im.median()), 3), corr=round(float(pk.corr().iloc[0, 1]), 3), n=len(pk),
                           model_below_bus_share=round(float((pk.im < pk.ib).mean()), 3)),
           speed_kmh_7_9=dict(bus=round(float(ok[ok.h.isin([7, 8])].km.sum() / ok[ok.h.isin([7, 8])].bus.sum() * 3600), 1),
                              model_car=round(float(ok[ok.h.isin([7, 8])].km.sum() / ok[ok.h.isin([7, 8])].model.sum() * 3600), 1),
                              free_flow=round(float(ok[ok.h.isin([7, 8])].km.sum() / ok[ok.h.isin([7, 8])].free.sum() * 3600), 1)))
print(json.dumps(res, indent=1, ensure_ascii=False)); json.dump(res, open(OUT + "predkosci_rt.json", "w", encoding="utf8"), indent=1, ensure_ascii=False)

BG, FG, GR = "#11161c", "#e6e6e6", "#8892a0"
fig, ax = plt.subplots(1, 2, figsize=(14, 5.8), facecolor=BG)
for x in ax:
    x.set_facecolor(BG); x.tick_params(colors=FG); x.grid(color=GR, alpha=.2)
    for s in x.spines.values(): s.set_color(GR)
ax[0].plot(prof.index, prof.bus, "o-", color="#ffd166", label="autobusy ZDiT (pomiar RT)"); ax[0].plot(prof.index, prof.model, "o-", color="#4cc9f0", label="auta w modelu (C3 berlin7)")
ax[0].axhline(1, color=GR, ls="--", lw=.8); ax[0].set_xlabel("godzina"); ax[0].set_ylabel("czas przejazdu / czas o 20–21 (mediana odcinków)"); ax[0].set_title("Kiedy zwalnia ruch", color=FG)
ax[0].legend(facecolor=BG, edgecolor=GR, labelcolor=FG)
ax[1].scatter(pk.im, pk.ib, s=6, alpha=.4, color="#f72585"); m = max(pk.im.quantile(.99), pk.ib.quantile(.99))
ax[1].plot([1, m], [1, m], color=GR, ls="--", lw=.8); ax[1].set_xlim(.8, m); ax[1].set_ylim(.8, m)
ax[1].set_xlabel("model: indeks szczytu"); ax[1].set_ylabel("autobus: indeks szczytu"); ax[1].set_title(f"Szczyt 7–9 i 15–17 na odcinkach (n = {len(pk)}, r = {res['peak_index']['corr']})", color=FG)
for x in ax: x.xaxis.label.set_color(FG); x.yaxis.label.set_color(FG)
cap = ("Jak czytać: lewy – linie = mediana po odcinkach czasu przejazdu w danej godzinie podzielonego przez czas tego samego odcinka o 20–21; żółta = autobusy ZDiT z pomiaru GPS (easy-GTFS-RT, "
       "tabela tidy, wtorek 8.12.2026), niebieska = auta w modelu na linkach wzdłuż tego odcinka. Prawy – punkt = odcinek między przystankami, średni indeks w godzinach 7–9 i 15–17; "
       "przerywana = zgodność 1:1, punkty nad nią = model ma za mały korek. Autobus czeka też na przystankach i przy wsiadaniu, więc porównujemy zmianę w ciągu dnia, nie prędkość. "
       "Skrypt: reports/przeglad/predkosci_rt.py")
fig.tight_layout(rect=(0, .1, 1, 1)); fig.text(.01, .01, textwrap.fill(cap, 210), color=GR, fontsize=8, va="bottom")
fig.savefig(OUT + "predkosci_rt.png", dpi=130, facecolor=BG)
