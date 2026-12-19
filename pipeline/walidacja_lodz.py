"""L7: walidacja natężeń runu Łodzi względem pomiarów (D5): dopasowanie i walidacja GPR 2025 + SMH 2022, SMH tab. 3, mapa 2018.

Użycie: uv run python -W ignore pipeline/walidacja_lodz.py <output_runu> [<output_runu> ...] <katalog_raportu>
Model: pojazdy z eventów ostatniej iteracji (`entered link`), klasa po id pojazdu (h… = ciężkie, reszta = lekkie, Kutno D20),
× 1 / flowCapacityFactor (D3: 1%). Kilka runów = średnia. Natężenie liczone w pojazdach (nie pce).
Pomiary (scenarios/lodz/validation/):
  liczniki_linki.csv: na link cel = klasa × udział kierunku (GPR: SDRDR, DW: SDRR; SMH: doba, 0,5 na kierunek), suma po linkach odcinka
  walidacja_tab3.csv: SDR ulicy (SMH 2022 tab. 3) vs mediana przekrojów ulicy w modelu (ZAŁOŻENIE: tabela podaje wartość reprezentatywną)
  walidacja_2018.csv: SDR przekroju z danych Mapy akustycznej 2018 vs przekrój modelu (tylko przekroje w Łodzi z linkami)
Metryki (w procentach, wartości bezwzględne obok): %RMSE = RMSE / średnia pomiaru (FHWA), MAPE, RMSPE, GEH dobowy / 24 (godzina średnia),
mediana model/pomiar, R² regresji pomiar ~ model. Wykresy: scatter (model X, pomiar Y, OLS) i mapa punktów (model/pomiar).
"""
import textwrap
import io
import json
import os
import re
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import zstandard
from lxml import etree

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.style.use("dark_background")
runs, OUT = [Path(a) for a in sys.argv[1:-1]], Path(sys.argv[-1])
OUT.mkdir(parents=True, exist_ok=True)
VAL = Path("scenarios/lodz/validation")
# do porównania starego i nowego przypięcia (audyt L8 r.4): LICZNIKI=liczniki_linki_v1.csv TAB3=walidacja_tab3_v1.csv
LICZNIKI, TAB3 = os.environ.get("LICZNIKI", "liczniki_linki.csv"), os.environ.get("TAB3", "walidacja_tab3.csv")
LIGHT = ["osobowe_dr", "mikrobusy_dr", "motocykle_dr", "lekkie_ciez_dr"]
HEAVY = ["ciez_bez_przycz_dr", "ciez_z_przycz_dr", "autobusy_dr", "ciagniki_dr"]


# Linki wjazdowe stref granicznych: pojazdy zaczynają na nich trasę („vehicle enters traffic”, bez „entered link”), a w rzeczywistości
# przez licznik przejeżdżają, więc tam (i tylko tam) liczymy też starty (ERRORS 10: GPR 91824 miał 50 zamiast 31,7 tys. w jednym kierunku).
_b = pd.read_csv("scenarios/lodz/demand/border_links.csv", dtype=str)
ENTRY = set(_b[_b.kind == "entry"].link)


def volumes(d):
    s = float(etree.parse(str(d / "output_config.xml")).find(".//module[@name='qsim']/param[@name='flowCapacityFactor']").get("value"))
    cache, ev = d / "link_volumes_d30.csv", d / "output_events.xml.zst"  # D30: counts per link cached next to the events
    if cache.exists() and (not ev.exists() or cache.stat().st_mtime >= ev.stat().st_mtime):  # D33: small GHA artifact has the cache without events
        c = pd.read_csv(cache, dtype={"link": str}).set_index("link")
        return c.light[c.light > 0] / s, c.heavy[c.heavy > 0] / s
    light, heavy = {}, {}
    pat = re.compile(r'type="entered link" link="([^"]+)" vehicle="([^"]+)"')
    start = re.compile(r'type="vehicle enters traffic".* link="([^"]+)" vehicle="([^"]+)"')
    with zstandard.ZstdDecompressor().stream_reader(open(d / "output_events.xml.zst", "rb")) as f:
        for line in io.TextIOWrapper(f, encoding="utf-8"):
            if 'type="entered link"' in line:  # D30: cheap test before the regex (most lines are other events)
                m = pat.search(line)
            elif 'type="vehicle enters traffic"' in line:
                m = start.search(line)
                if m and m[1] not in ENTRY:
                    m = None
            else:
                continue
            if m:
                tgt = heavy if m[2].startswith("h") else light
                tgt[m[1]] = tgt.get(m[1], 0) + 1
    pd.DataFrame({"light": pd.Series(light, dtype=float), "heavy": pd.Series(heavy, dtype=float)}).fillna(0).rename_axis("link").to_csv(cache)
    return pd.Series(light, dtype=float) / s, pd.Series(heavy, dtype=float) / s


vl, vh = zip(*(volumes(d) for d in runs))
VL = pd.concat(vl, axis=1).fillna(0).mean(axis=1)
VH = pd.concat(vh, axis=1).fillna(0).mean(axis=1)
# przegląd 2026-12-15 (ryzyko 3): GPR i SMH liczą autobusy, model ich nie ma na jezdniach; dodajemy przejazdy z rozkładu ZDiT (autobusy_linki.py).
# AUTOBUSY=0 odtwarza walidacje sprzed tej zmiany.
BUS = os.environ.get("AUTOBUSY", "1") != "0"
if BUS:
    VH = VH.add(pd.read_csv(VAL / "autobusy_linki.csv", dtype={"link": str}).set_index("link").buses.astype(float), fill_value=0)
VT = VL.add(VH, fill_value=0)


def metrics(m, o):
    m, o = np.asarray(m, float), np.asarray(o, float)
    ok = o > 0
    m, o = m[ok], o[ok]
    if not len(o):
        return {"n": 0}
    geh = np.sqrt(2 * (m - o) ** 2 / np.maximum(m + o, 1e-9)) / np.sqrt(24)
    A = np.vstack([m, np.ones_like(m)]).T
    coef, res, *_ = np.linalg.lstsq(A, o, rcond=None)
    r2 = 1 - ((o - A @ coef) ** 2).sum() / ((o - o.mean()) ** 2).sum() if len(o) > 2 else np.nan
    return {"n": int(len(o)), "obs_mean": round(float(o.mean())), "model_mean": round(float(m.mean())),
            "rmse": round(float(np.sqrt(((m - o) ** 2).mean()))), "pct_rmse_fhwa": round(float(np.sqrt(((m - o) ** 2).mean()) / o.mean() * 100), 1),
            "mape": round(float((np.abs(m - o) / o).mean() * 100), 1), "rmspe": round(float(np.sqrt((((m - o) / o) ** 2).mean()) * 100), 1),
            "median_ratio": round(float(np.median(m / o)), 3), "geh_lt5_share": round(float((geh < 5).mean()), 3),
            "sqv10k": round(float((1 / (1 + np.sqrt((m - o) ** 2 / (10000 * o)))).mean()), 3),  # Friedrich et al. 2019, daily volumes (f = 10000)
            "ols_slope": round(float(coef[0]), 3), "r2": round(float(r2), 3)}


# --- liczniki GPR + SMH: odcinek = suma linków ---------------------------------------------------------------------
c = pd.read_csv(VAL / LICZNIKI, dtype={"link": str, "nr": str})
c["obs_l"] = c[LIGHT].sum(axis=1) * c.udzial_kier
c["obs_h"] = c[HEAVY].sum(axis=1) * c.udzial_kier
c["mod_l"], c["mod_h"] = c.link.map(VL).fillna(0), c.link.map(VH).fillna(0)
sec = c.groupby("nr").agg(klasa=("klasa", "first"), droga=("droga", "first"), fit=("fit", "first"), E=("E", "first"), N=("N", "first"),
                          obs_l=("obs_l", "sum"), obs_h=("obs_h", "sum"), mod_l=("mod_l", "sum"), mod_h=("mod_h", "sum")).reset_index()
sec["src"] = np.where(sec.klasa == "SMH", "SMH", "GPR")
gp = pd.read_csv(VAL / "gpr_punkty.csv", dtype={"nr": str}).drop_duplicates("nr").set_index("nr")  # współrzędne punktów GPR (w liczniki_linki tylko SMH)
sec["E"], sec["N"] = sec.E.fillna(sec.nr.map(gp.E)), sec.N.fillna(sec.nr.map(gp.N))
rep = {"runs": [str(r) for r in runs], "autobusy_z_rozkladu": BUS, "counts": {}}
for name, q in (("dopasowanie", sec[sec.fit]), ("walidacja", sec[~sec.fit])):
    rep["counts"][name] = {cls: {**{src: metrics(q[q.src == src][f"mod_{k}"], q[q.src == src][f"obs_{k}"]) for src in ("GPR", "SMH")},
                                 "razem": metrics(q[f"mod_{k}"], q[f"obs_{k}"])} for cls, k in (("lekkie", "l"), ("ciezkie", "h"))}
sec.to_csv(OUT / "liczniki_model.csv", index=False, lineterminator="\n")

# --- SMH tab. 3 ---------------------------------------------------------------------------------------------------
t3 = pd.read_csv(VAL / TAB3, keep_default_na=False)
t3["model"] = [float(np.median([sum(VT.get(l, 0) for l in s_.split()) for s_ in secs.split(";")])) if secs else np.nan for secs in t3.sections]
t3["model_max"] = [float(np.max([sum(VT.get(l, 0) for l in s_.split()) for s_ in secs.split(";")])) if secs else np.nan for secs in t3.sections]
# audyt L8 r.4: PDF nie definiuje SDR ulicy; na mapie 2018 wartość z tab. 3 jest bliższa górnym przekrojom ulicy niż medianie (60.-95. percentyl)
t3["model_p75"] = [float(np.percentile([sum(VT.get(l, 0) for l in s_.split()) for s_ in secs.split(";")], 75)) if secs else np.nan for secs in t3.sections]
t3v = t3.dropna(subset=["model"])
rep["tab3"] = {"mediana_przekrojow": metrics(t3v.model, t3v.sdr), "p75_przekrojow": metrics(t3v.model_p75, t3v.sdr),
               "maksimum_przekrojow": metrics(t3v.model_max, t3v.sdr)}
t3.drop(columns=["sections"]).to_csv(OUT / "tab3_model.csv", index=False, lineterminator="\n")

# --- mapa 2018 ----------------------------------------------------------------------------------------------------
m18 = pd.read_csv(VAL / "walidacja_2018.csv", keep_default_na=False)
m18 = m18[(m18.links != "") & m18.in_city.astype(str).eq("True")].copy()
m18["model"] = [sum(VT.get(l, 0) for l in s_.split()) for s_ in m18.links]
m18["model_h"] = [sum(VH.get(l, 0) for l in s_.split()) for s_ in m18.links]
rep["mapa2018"] = {"wszystkie": metrics(m18.model, m18.sdr)}
for lo, hi in ((0, 5000), (5000, 15000), (15000, 30000), (30000, 1e9)):
    q = m18[(m18.sdr >= lo) & (m18.sdr < hi)]
    rep["mapa2018"][f"sdr_{int(lo)}_{int(min(hi, 99999))}"] = metrics(q.model, q.sdr)
m18[["oid", "x", "y", "sdr", "heavy", "model", "model_h"]].to_csv(OUT / "mapa2018_model.csv", index=False, lineterminator="\n")
(OUT / "walidacja.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")

# --- wykresy ------------------------------------------------------------------------------------------------------
fig, axs = plt.subplots(2, 3, figsize=(18, 11.5))
pairs = [(sec[sec.fit], "l", "liczniki: dopasowanie, lekkie"), (sec[~sec.fit], "l", "liczniki: walidacja, lekkie"),
         (sec, "h", "liczniki: ciężkie (wszystkie)")]
for ax, (q, k, title) in zip(axs[0], pairs):
    for src, col in (("GPR", "#2e86ab"), ("SMH", "#f18f01")):
        z = q[q.src == src]
        ax.scatter(z[f"mod_{k}"], z[f"obs_{k}"], s=22, color=col, label=src, alpha=0.85)
    mm = metrics(q[f"mod_{k}"], q[f"obs_{k}"])
    lim = max(q[f"mod_{k}"].max(), q[f"obs_{k}"].max()) * 1.05
    ax.plot([0, lim], [0, lim], color="0.6", lw=0.8, ls="--")
    if mm["n"] > 2:
        xs = np.array([0, lim])
        ax.plot(xs, mm["ols_slope"] * xs + (mm["obs_mean"] - mm["ols_slope"] * mm["model_mean"]), color="#d1495b", lw=1.2)
    ax.set_xlim(0, lim); ax.set_ylim(0, lim)
    ax.set_title(f"{title}\nn={mm['n']}, %RMSE {mm.get('pct_rmse_fhwa')}%, MAPE {mm.get('mape')}%, R² {mm.get('r2')}", fontsize=9)
    ax.set_xlabel("model [poj./dobę, 100%]"); ax.set_ylabel("pomiar [poj./dobę]"); ax.legend(fontsize=8)
for ax, (x, y, title, mm) in zip(axs[1][:2], ((t3v.model, t3v.sdr, "SMH 2022 tab. 3: ulice (mediana przekrojów)", rep["tab3"]["mediana_przekrojow"]),
                                              (m18.model, m18.sdr, "Mapa akustyczna 2018: przekroje w Łodzi", rep["mapa2018"]["wszystkie"]))):
    ax.scatter(x, y, s=8 if len(x) > 200 else 22, color="#3ddc97", alpha=0.4 if len(x) > 200 else 0.85)
    lim = max(x.max(), y.max()) * 1.05
    ax.plot([0, lim], [0, lim], color="0.6", lw=0.8, ls="--")
    xs = np.array([0, lim])
    ax.plot(xs, mm["ols_slope"] * xs + (mm["obs_mean"] - mm["ols_slope"] * mm["model_mean"]), color="#d1495b", lw=1.2)
    ax.set_xlim(0, lim); ax.set_ylim(0, lim)
    ax.set_title(f"{title}\nn={mm['n']}, %RMSE {mm['pct_rmse_fhwa']}%, MAPE {mm['mape']}%, mediana model/pomiar {mm['median_ratio']}", fontsize=9)
    ax.set_xlabel("model [poj./dobę, 100%]"); ax.set_ylabel("pomiar [poj./dobę]")
ax = axs[1][2]
city = gpd.read_file("scenarios/lodz/area/gmina.geojson").geometry.iloc[0]
gpd.GeoSeries([city]).boundary.plot(ax=ax, color="0.5", lw=0.8)
q = sec[sec.obs_l > 0].copy()
q["r"] = (q.mod_l / q.obs_l).clip(0, 2)
sc = ax.scatter(q.E, q.N, c=q.r, cmap="RdBu_r", vmin=0, vmax=2, s=np.where(q.fit, 40, 70), marker="o", edgecolor=np.where(q.fit, "k", "w"), lw=0.6)
fig.colorbar(sc, ax=ax, shrink=0.7, label="model / pomiar (lekkie)")
ax.set_aspect("equal"); ax.set_axis_off(); ax.set_title("liczniki: model / pomiar (biała obwódka = walidacja)", fontsize=9)
fig.text(0.01, 0.005, textwrap.fill("Jak czytać: punkty = przekroje pomiarowe; oś X = model (pojazdy/dobę po przeskalowaniu × 1/próbka, średnia runów), oś Y = pomiar; "
         "przerywana = zgodność 1:1, czerwona = regresja OLS. Górny rząd: GPR 2025 (niebieskie) i SMH 2022 (pomarańczowe) w podziale D5. "
         "Dolny rząd: walidacja SMH tab. 3 (79 ulic) i dane wejściowe Mapy akustycznej 2018 (stan 2018) oraz mapa ilorazu model/pomiar. "
         "%RMSE wg FHWA = RMSE / średnia pomiaru. Skrypt: pipeline/walidacja_lodz.py", 250), fontsize=8)  # D30: pre-wrapped, wrap=True took ~60 s in tight_layout
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(OUT / "walidacja.png", dpi=110)
print(json.dumps(rep, indent=1, ensure_ascii=False))
