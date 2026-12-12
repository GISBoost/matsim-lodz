"""L8 runda 4, krok 1: audyt przypięcia liczników (SMH 2022 tab. 18, GPR 2025) do linków sieci. Bez runów MATSim.

Dla każdego licznika z `scenarios/lodz/validation/liczniki_linki.csv`: link(i) użyte, nazwa/ref OSM, odległość, liczba kierunków,
jednokierunkowość (OSM `oneway`), jezdnie równoległe tej samej drogi pominięte w przekroju, pomiar, Mapa 2018 w tym miejscu,
model (średnia dwóch seedów z `liczniki_model.csv` walidacji v2). Nazw ulic punktów SMH źródło nie podaje (PDF: tylko współrzędne,
JSON: PKT_NAME), więc nazwa ulicy pochodzi z OSM; zgodność współrzędnych PDF-JSON sprawdzona osobno (<= 5,3 m).
Pliki: liczniki_linki_v1.csv = przypięcie przed audytem, liczniki_linki.csv = po audycie (pipeline/pomiary_lodz.py, reguły R1-R4 w audyt_licznikow.md).
Część 2: SDR ulicy z tab. 3 względem Mapy 2018 (bez modelu): który statystyk przekrojów ulicy odtwarza wartość z tabeli.
Użycie (z katalogu repo): uv run python -W ignore reports/L8_kalibracja/audyt_licznikow.py reports/L8_kalibracja/audyt_licznikow
Wyjścia: <prefiks>.csv, <prefiks>_tab3.csv, <prefiks>.png, <prefiks>.json.
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import osmium
import pandas as pd
from shapely.geometry import LineString, Point

sys.path.insert(0, "pipeline")
from g5_gpr import links  # noqa: E402

VAL = Path("scenarios/lodz/validation")
MAJOR = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "motorway_link", "trunk_link", "primary_link",
         "secondary_link", "tertiary_link"}
HALF, PAR, WIDE = 60, 30, 150  # jak config/lodz.toml [counts]; WIDE = promień szukania jezdni pominiętych
OUT = sys.argv[1]
CNT, CNT_OLD = VAL / "liczniki_linki.csv", VAL / "liczniki_linki_v1.csv"
RUNS_OLD, RUNS_NEW = ["walidacja_v2_N1cv_s4711", "walidacja_v2_N1cv_s1"], ["walidacja_v3_N1cv_s4711", "walidacja_v3_N1cv_s1"]

g = links()
want = set(g.origid.dropna().astype(str))


class Tags(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.t = {}

    def way(self, w):
        if str(w.id) in want:
            self.t[str(w.id)] = {k: w.tags.get(k, "") for k in ("name", "ref", "oneway", "lanes")}


h = Tags()
h.apply_file("data/raw/osm/lodzkie-261015.osm.pbf")
for k in ("name", "ref", "oneway", "lanes"):
    g[k] = g.origid.astype(str).map(lambda o: h.t.get(o, {}).get(k, ""))
g = g.set_index("link", drop=False)
gm = g[g.hw.isin(MAJOR)]

c = pd.read_csv(CNT, dtype={"nr": str, "link": str})
gp = pd.read_csv(VAL / "gpr_punkty.csv", dtype={"nr": str}).drop_duplicates("nr").set_index("nr")
v18 = pd.read_csv(VAL / "walidacja_2018.csv", keep_default_na=False)
v18 = v18[v18.sdr > 0]
def load(runs):
    m = pd.concat([pd.read_csv(f"reports/L8_kalibracja/{r}/liczniki_model.csv", dtype={"nr": str}).set_index("nr") for r in runs], keys=runs)
    return m.groupby(level=1)[["obs_l", "obs_h", "mod_l", "mod_h"]].mean(), m.mod_l.unstack(0).pipe(lambda d: (d.iloc[:, 0] - d.iloc[:, 1]).abs())


mean_old, _ = load(RUNS_OLD)
mean, spread = load(RUNS_NEW)
c_old_raw = pd.read_csv(CNT_OLD, dtype={"nr": str, "link": str})
c_old = c_old_raw.drop_duplicates(["nr", "link"])
old_links = {k: (" ".join(sorted(q.link)), round(float(q.udzial_kier.sum()), 3)) for k, q in c_old.groupby("nr")}

rows = []
for nr, q in c.groupby("nr", sort=False):
    smh = q.klasa.iloc[0] == "SMH"
    q = q.drop_duplicates(["nr", "link"])
    ls = list(q.link)
    x, y = (q.E.iloc[0], q.N.iloc[0]) if smh else (gp.loc[nr, "E"], gp.loc[nr, "N"])
    p = Point(x, y)
    used = g.loc[ls]
    d_used = [round(g.geometry[l].distance(p), 1) for l in ls]
    b0 = used.bearing.iloc[0]

    def sgn(b):
        dd = (b - b0 + 180) % 360 - 180
        return 1 if abs(dd) <= PAR else (-1 if abs(dd) >= 180 - PAR else 0)

    used_dirs = sorted({sgn(b) for b in used.bearing})
    # przekrój jak w generatorze (pomiary_lodz.transect): prostopadły do najbliższego linku głównego, HALF m na stronę (2*HALF, gdy jeden kierunek)
    i0 = gm.geometry.distance(p).idxmin()
    br = gm.bearing[i0]
    base = gm.geometry[i0]
    pp = base.interpolate(base.project(p))
    skipped = []
    for half in (HALF, 2 * HALF):
        bb = math.radians(br + 90)
        tl = LineString([(pp.x - math.sin(bb) * half, pp.y - math.cos(bb) * half), (pp.x + math.sin(bb) * half, pp.y + math.cos(bb) * half)])
        cand = gm[gm.geometry.intersects(tl)]
        dirs = {1 if abs((b - br + 180) % 360 - 180) <= PAR else -1 for b in cand.bearing if min(abs((b - br + 180) % 360 - 180), 180 - abs((b - br + 180) % 360 - 180)) <= PAR}
        if len(dirs) == 2 or half == 2 * HALF:
            break
    for r in cand.itertuples():
        dd = (r.bearing - br + 180) % 360 - 180
        if (abs(dd) <= PAR or abs(dd) >= 180 - PAR) and r.link not in ls:
            skipped.append(f"{r.link}({r.hw},{r.oneway or '-'},{r.geometry.distance(p):.0f}m,{'zgodny' if abs(dd) <= PAR else 'przeciwny'},{r.name})")
    dist_all = g.geometry.distance(p)
    nearest = g.loc[dist_all.idxmin()]
    a = v18[(v18.x - x) ** 2 + (v18.y - y) ** 2 <= 100 ** 2]
    a = a.iloc[int(np.argmin(((a.x - x) ** 2 + (a.y - y) ** 2).values))] if len(a) else None
    m, mo = mean.loc[nr], mean_old.loc[nr]
    ol = old_links[nr]
    zm = []
    if ol[0] != " ".join(sorted(ls)):
        zm.append(f"link: {ol[0]} -> {' '.join(sorted(ls))}")
    if abs(ol[1] - round(float(q.udzial_kier.sum()), 3)) > 0.02:
        zm.append(f"udział kierunków {ol[1]} -> {round(float(q.udzial_kier.sum()), 3)}")
    if (c_old_raw.nr == nr).sum() != (c_old.nr == nr).sum():
        zm.append(f"duplikaty usunięte ({(c_old_raw.nr == nr).sum()} -> {(c_old.nr == nr).sum()} wierszy)")
    rows.append(dict(
        nr=nr, zrodlo="SMH" if smh else "GPR", klasa=q.klasa.iloc[0], fit=bool(q.fit.iloc[0]), E=round(x), N=round(y),
        zrodlo_opis=(f"{q.droga.iloc[0]} {q.nazwa.iloc[0]}" if not smh else "(brak nazwy w źródle)"),
        links=" ".join(ls), osm_name="|".join(sorted({n for n in used.name if n})), osm_ref="|".join(sorted({n for n in used.ref if n})),
        hw="|".join(sorted(set(used.hw))), oneway="|".join(sorted({o or "-" for o in used.oneway})), lanes="|".join(used.lanes),
        dist_m=max(d_used), nearest_any=f"{nearest['name']} ({nearest.hw}, {dist_all.min():.0f} m)", nearest_is_used=bool(nearest.link in ls),
        n_links=len(ls), n_dirs=len(used_dirs), skipped_parallel=" ".join(skipped), udzial_kier=float(q.udzial_kier.iloc[0]),
        pomiar_dob=float(q.sdr.iloc[0]) if smh else float(q.sdrdr.iloc[0] if pd.notna(q.sdrdr.iloc[0]) else q.sdr.iloc[0]),
        zmiana="; ".join(zm), obs_l_stare=mo.obs_l, mod_l_stare=mo.mod_l, mod_h_stare=mo.mod_h,
        obs_l=m.obs_l, obs_h=m.obs_h, mod_l=m.mod_l, mod_h=m.mod_h, seed_diff_l=spread.get(nr, np.nan),
        mapa2018=float(a.sdr) if a is not None else np.nan, mapa2018_links=a.links if a is not None else "",
        mapa2018_dist=round(float(math.hypot(a.x - x, a.y - y))) if a is not None else np.nan,
    ))
A = pd.DataFrame(rows)
# GPR: numer drogi ze źródła (kolumna droga i nawiasy DK/DW w nazwie odcinka) vs OSM ref linków; SMH bez numeru
digits = lambda t: {re.sub(r"\D", "", x) for x in re.findall(r"[A-Za-z]*\d+", str(t))} - {""}
A["ref_zgodny"] = [None if r.zrodlo == "SMH" else bool(digits(r.zrodlo_opis.split()[0] + " " + " ".join(re.findall(r"\((?:DK|DW)\s*\d+[a-z]?\)", r.zrodlo_opis))) & digits(r.osm_ref))
                   for r in A.itertuples()]
A["ratio_l"] = A.mod_l / A.obs_l
A["ratio_l_stare"] = A.mod_l_stare / A.obs_l_stare
A.to_csv(OUT + ".csv", index=False, lineterminator="\n")

# --- część 2: tab. 3 vs Mapa 2018 (bez modelu) ----------------------------------------------------------------------
t3 = pd.read_csv(VAL / "walidacja_tab3.csv", keep_default_na=False)
st = {}
for r in t3.itertuples():
    vals = []
    for sec in filter(None, r.sections.split(";")):
        mid = g.geometry[sec.split()[0]].interpolate(0.5, normalized=True)
        d = np.hypot(v18.x - mid.x, v18.y - mid.y)
        if d.min() <= 60:
            vals.append(float(v18.sdr[d.idxmin()]))
    st[r.lp] = vals
T = pd.DataFrame([dict(lp=r.lp, ulica=r.ulica, sdr=r.sdr, n_przekrojow_2018=len(st[r.lp]),
                       **{f"mapa2018_p{q}": (np.percentile(st[r.lp], q) if st[r.lp] else np.nan) for q in (50, 75, 100)}) for r in t3.itertuples()])
smh = A[A.zrodlo == "SMH"]
T["smh_pomiar_max"] = [smh[smh.osm_name.str.lower() == str(n).split("|")[0].lower()].pomiar_dob.max() if n else np.nan for n in t3.osm_names]
T.to_csv(OUT + "_tab3.csv", index=False, lineterminator="\n")
ok = T[T.n_przekrojow_2018 >= 3]
scan = {}
for q in (50, 60, 70, 75, 80, 90, 95, 100):
    x = np.array([np.percentile(st[l], q) for l in ok.lp])
    scan[q] = dict(suma_mapa_do_tab3=round(float(x.sum() / ok.sdr.sum()), 2), pct_rmse=round(float(np.sqrt(((x - ok.sdr) ** 2).mean()) / ok.sdr.mean() * 100), 1))
ties = T.sdr[T.sdr.duplicated(keep=False)]
smh_cmp = T.dropna(subset=["smh_pomiar_max"])
summary = dict(n_ulic=len(T), n_z_mapa2018_ge3=len(ok), skan_percentyli=scan, ulice_z_ta_sama_wartoscia=int(len(ties)), grupy_tych_samych_wartosci=int(ties.nunique()),
               ulice_z_punktem_smh=len(smh_cmp), tab3_ge_punkt_smh=int((smh_cmp.sdr >= smh_cmp.smh_pomiar_max).sum()),
               mediana_tab3_do_punktu_smh=round(float((smh_cmp.sdr / smh_cmp.smh_pomiar_max).median()), 2))
Path(OUT + ".json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(summary, indent=1, ensure_ascii=False))

# --- mapa ---------------------------------------------------------------------------------------------------------------
import geopandas as gpd  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.style.use("dark_background")
city = gpd.read_file("scenarios/lodz/area/gmina.geojson").geometry.iloc[0]
fig, axs = plt.subplots(1, 2, figsize=(17, 8.6), gridspec_kw={"width_ratios": [1.15, 1]})
ax = axs[0]
gpd.GeoSeries([city]).boundary.plot(ax=ax, color="0.55", lw=0.8)
chg = A.zmiana != ""
for src, mk in (("GPR", "s"), ("SMH", "^")):
    z = A[(A.zrodlo == src) & ~chg]
    ax.scatter(z.E, z.N, marker=mk, s=40, color="#6c8ebf", edgecolor="k", lw=0.4, label=f"{src}: bez zmiany ({len(z)})", zorder=3)
    z = A[(A.zrodlo == src) & chg]
    ax.scatter(z.E, z.N, marker=mk, s=130, color="#f18f01", edgecolor="w", lw=1.0, label=f"{src}: zmienione przypięcie ({len(z)})", zorder=5)
for r in A[chg | A.nr.isin(["PD4", "PD17", "PD18", "PD24", "PD26", "10056"])].itertuples():
    ax.annotate(r.nr, (r.E, r.N), xytext=(5, 5), textcoords="offset points", fontsize=8, color="#f18f01" if r.zmiana else "w")
ax.legend(fontsize=8, loc="lower left"); ax.set_aspect("equal")
b = city.buffer(5000).bounds
ax.set_xlim(b[0], b[2]); ax.set_ylim(b[1], b[3])
ax.set_title("Liczniki GPR 2025 i SMH 2022: które przypięcia zmienił audyt", fontsize=10)
ax = axs[1]
qs = sorted(scan)
ax.plot(qs, [scan[q]["suma_mapa_do_tab3"] for q in qs], "o-", color="#3ddc97", label="suma statystyki z Mapy 2018 / suma tab. 3")
ax.axhline(1, color="0.6", ls="--", lw=0.8)
ax.set_xlabel("percentyl przekrojów ulicy na Mapie 2018 (50 = mediana, 100 = maksimum)"); ax.set_ylabel("suma Mapa 2018 / suma tab. 3")
ax2 = ax.twinx()
ax2.plot(qs, [scan[q]["pct_rmse"] for q in qs], "s-", color="#f18f01", label="%RMSE (FHWA) względem tab. 3")
ax2.set_ylabel("%RMSE względem tab. 3 [%]")
ax.set_title(f"Co oznacza SDR ulicy w tab. 3? ({len(ok)} ulic z >= 3 przekrojami Mapy 2018, bez modelu)", fontsize=10)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, fontsize=8, loc="lower right")
fig.text(0.01, 0.005, "Jak czytać: lewy panel = położenie 124 liczników (kwadrat GPR, trójkąt SMH); pomarańczowe = przypięcie zmienione przez audyt (reguły w audyt_licznikow.md), niebieskie = bez zmiany, "
         "podpisane też podejrzane punkty z rundy 3 (10056 leży poza kadrem, na północnej granicy sieci). Prawy panel: dla każdej ulicy z tab. 3 bierzemy wartości Mapy 2018 na jej przekrojach i liczymy percentyl; "
         "zielona = suma tych wartości / suma tab. 3 (1,0 = zgodność), pomarańczowa = %RMSE (niżej = lepiej). Mediana (50) zaniża tab. 3 o ok. 30%. "
         "Źródła: SMH 2022 Łódź (LEMITOR), GPR 2025 GDDKiA, Mapa akustyczna 2018. Skrypt: reports/L8_kalibracja/audyt_licznikow.py", fontsize=7.5, wrap=True)
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig(OUT + ".png", dpi=120)
