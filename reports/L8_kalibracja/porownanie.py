"""L8: porównanie wariantów (walidacja_lodz.py + diag_klasy.py w każdym katalogu walidacji).
Użycie: [SCATTER=<etykieta>] uv run python -W ignore reports/L8_kalibracja/porownanie.py <out_prefix> <etykieta>=<katalog_walidacji> ...
Opcjonalnie w katalogu walidacji: queues.json (pipeline/queues.py, okno 6-9 h) i check.json (pipeline/check_events.py) -> wiersze opóźnienia i stuck.
SCATTER=<etykieta>: dodatkowy PNG <out_prefix>_scatter.png (model X, pomiar Y) dla tego wariantu.
Wyjście: <out_prefix>.json, <out_prefix>.md (tabela), <out_prefix>.png (wykres z podpisem „Jak czytać”)."""
import json
import os
import sys
from functools import reduce
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
plt.style.use("dark_background")

out, var = sys.argv[1], [a.split("=", 1) for a in sys.argv[2:]]
SETS = [("walidacja GPR lekkie", ("counts", "walidacja", "lekkie", "GPR")), ("walidacja SMH lekkie", ("counts", "walidacja", "lekkie", "SMH")),
        ("walidacja ciężkie", ("counts", "walidacja", "ciezkie", "razem")), ("dopasowanie lekkie", ("counts", "dopasowanie", "lekkie", "razem")),
        ("SMH tab. 3 (mediana)", ("tab3", "mediana_przekrojow")), ("mapa 2018", ("mapa2018", "wszystkie"))]
CLASSES = ["primary", "secondary", "tertiary"]
rep = {}
for lab, d in var:
    w = json.load(open(Path(d) / "walidacja.json", encoding="utf-8"))
    k = json.load(open(Path(d) / "diag_klasy.json", encoding="utf-8"))
    def opt(f, *path):
        try:
            return reduce(lambda x, p: x[p], path, json.load(open(Path(d) / f, encoding="utf-8")))
        except (OSError, KeyError):
            return None
    cm = pd.read_csv(Path(d) / "liczniki_model.csv"); cm = cm[cm.nr == "PD17"]
    pd17 = float((cm.mod_l + cm.mod_h).iloc[0] / (cm.obs_l + cm.obs_h).iloc[0])
    get = lambda path: reduce(lambda x, p: x[p], path, w)
    rep[lab] = {"zbiory": {n: {m: get(p)[m] for m in ("n", "pct_rmse_fhwa", "median_ratio")} for n, p in SETS},
                "klasy_2018_suma_model_do_pomiaru": {c: k["wg_klasy"][c]["sum_model_vs_sum_pomiar"] for c in CLASSES},
                "PD17_model_do_pomiaru": round(pd17, 2), "opoznienie_6_9h": opt("queues.json", "time_share_in_delay"),
                "stuck": opt("check.json", "stuck")}
json.dump(rep, open(out + ".json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

md = ["| zbiór | n | " + " | ".join(f"{lab}: %RMSE / mediana" for lab, _ in var) + " |", "|---|---|" + "---|" * len(var)]
for n, _ in SETS:
    first = rep[var[0][0]]["zbiory"][n]
    md.append(f"| {n} | {first['n']} | " + " | ".join(f"{rep[l]['zbiory'][n]['pct_rmse_fhwa']:.1f}% / {rep[l]['zbiory'][n]['median_ratio']:.2f}"
                                                  for l, _ in var) + " |")
for c in CLASSES:
    md.append(f"| mapa 2018, {c}: suma model / suma pomiar | | " + " | ".join(f"{rep[l]['klasy_2018_suma_model_do_pomiaru'][c]:.2f}" for l, _ in var) + " |")
f = lambda v, fmt: "–" if v is None else format(v, fmt)
md.append("| PD17 (SMH, Śmigłego-Rydza): model / pomiar | | " + " | ".join(f(rep[l]["PD17_model_do_pomiaru"], ".2f") for l, _ in var) + " |")
md.append("| udział czasu jazdy w opóźnieniu 6–9 h | | " + " | ".join(f(rep[l]["opoznienie_6_9h"], ".1%") for l, _ in var) + " |")
md.append("| stuck | | " + " | ".join(f(rep[l]["stuck"], "d") for l, _ in var) + " |")
Path(out + ".md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))

cols = ["#9e9e9e", "#2e86ab", "#f18f01", "#c73e1d", "#3bb273"]
fig, axs = plt.subplots(1, 2, figsize=(15, 6), gridspec_kw={"width_ratios": [1.6, 1]})
wd = 0.8 / len(var)
for j, (lab, _) in enumerate(var):
    axs[0].bar([i + j * wd for i in range(len(SETS))], [rep[lab]["zbiory"][n]["pct_rmse_fhwa"] for n, _ in SETS], wd, color=cols[j], label=lab)
    axs[1].bar([i + j * wd for i in range(len(CLASSES))], [rep[lab]["klasy_2018_suma_model_do_pomiaru"][c] for c in CLASSES], wd, color=cols[j], label=lab)
axs[0].set_xticks([i + 0.4 - wd / 2 for i in range(len(SETS))], [f"{n}\n(n={rep[var[0][0]]['zbiory'][n]['n']})" for n, _ in SETS], fontsize=8)
axs[0].set_ylabel("%RMSE (FHWA) = RMSE / średnia pomiaru [%]"); axs[0].legend(fontsize=8); axs[0].set_title("Błąd natężeń dobowych wg zbioru pomiarów", fontsize=10)
axs[1].axhline(1, color="0.7", ls="--", lw=0.8)
axs[1].set_xticks([i + 0.4 - wd / 2 for i in range(len(CLASSES))], CLASSES)
axs[1].set_ylabel("suma modelu / suma pomiaru"); axs[1].set_title("Mapa 2018 w Łodzi wg klasy OSM linku przekroju", fontsize=10)
fig.text(0.01, 0.01, "Jak czytać: lewy panel = %RMSE (FHWA) natężeń dobowych dla zbiorów pomiarów (słupek = wariant modelu, niżej = lepiej; walidacja = punkty "
         "nieużyte w estymacji tła, D5). Prawy panel = suma natężeń modelu / suma natężeń z danych Mapy akustycznej 2018 na przekrojach danej klasy "
         "OSM (1,0 = zgodność; > 1 model za dużo). Źródła: GPR 2025, SMH 2022, Mapa akustyczna 2018. Skrypt: reports/L8_kalibracja/porownanie.py.",
         fontsize=7.5, wrap=True)
fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(out + ".png", dpi=120)

sc = os.environ.get("SCATTER")
if sc:
    d = dict(var)[sc]
    cm = pd.read_csv(Path(d) / "liczniki_model.csv"); ma = pd.read_csv(Path(d) / "mapa2018_model.csv")
    cm["m"], cm["o"] = cm.mod_l, cm.obs_l
    fig, axs = plt.subplots(1, 2, figsize=(14, 6.5))
    for ax, x, y, ttl, kw in [(axs[0], cm.m, cm.o, "Liczniki lekkie GPR+SMH (n=%d)" % len(cm), dict(c=np.where(cm.fit, "#2e86ab", "#f18f01"))),
                              (axs[1], ma.model, ma.sdr, "Mapa akustyczna 2018, przekroje (n=%d)" % len(ma), dict(c="#3bb273", alpha=0.3))]:
        ax.scatter(x, y, s=10, **kw); lim = max(x.max(), y.max()); ax.plot([0, lim], [0, lim], "--", color="0.7", lw=0.8)
        a, b = np.polyfit(x, y, 1); r2 = np.corrcoef(x, y)[0, 1] ** 2
        ax.plot([0, lim], [b, a * lim + b], color="#c73e1d", lw=1.2, label=f"OLS: y = {a:.2f}x + {b:.0f}, R² = {r2:.2f}")
        ax.set_xlabel("model [pojazdy/dobę]"); ax.set_ylabel("pomiar [pojazdy/dobę]"); ax.set_title(ttl, fontsize=10); ax.legend(fontsize=8)
    fig.suptitle(f"Model vs pomiar: {sc}", fontsize=11)
    fig.text(0.01, 0.01, "Jak czytać: oś X = natężenie dobowe modelu, oś Y = pomiar; linia przerywana y = x (zgodność), czerwona = regresja OLS pomiar ~ model. Lewy panel: niebieskie = "
             "punkty dopasowania tła, pomarańczowe = walidacja (D5). Prawy: wszystkie przekroje Mapy akustycznej 2018 w Łodzi. Źródła: GPR 2025, SMH 2022, mapa 2018. "
             "Skrypt: reports/L8_kalibracja/porownanie.py.", fontsize=7.5, wrap=True)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97)); fig.savefig(out + "_scatter.png", dpi=120)
