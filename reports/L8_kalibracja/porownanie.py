"""L8: porównanie wariantów (walidacja_lodz.py + diag_klasy.py w każdym katalogu walidacji).
Użycie: uv run python -W ignore reports/L8_kalibracja/porownanie.py <out_prefix> <etykieta>=<katalog_walidacji> ...
Wyjście: <out_prefix>.json, <out_prefix>.md (tabela), <out_prefix>.png (wykres z podpisem „Jak czytać”)."""
import json
import sys
from functools import reduce
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    get = lambda path: reduce(lambda x, p: x[p], path, w)
    rep[lab] = {"zbiory": {n: {m: get(p)[m] for m in ("n", "pct_rmse_fhwa", "median_ratio")} for n, p in SETS},
                "klasy_2018_suma_model_do_pomiaru": {c: k["wg_klasy"][c]["sum_model_vs_sum_pomiar"] for c in CLASSES}}
json.dump(rep, open(out + ".json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

md = ["| zbiór | n | " + " | ".join(f"{lab}: %RMSE / mediana" for lab, _ in var) + " |", "|---|---|" + "---|" * len(var)]
for n, _ in SETS:
    first = rep[var[0][0]]["zbiory"][n]
    md.append(f"| {n} | {first['n']} | " + " | ".join(f"{rep[l]['zbiory'][n]['pct_rmse_fhwa']:.1f}% / {rep[l]['zbiory'][n]['median_ratio']:.2f}"
                                                  for l, _ in var) + " |")
for c in CLASSES:
    md.append(f"| mapa 2018, {c}: suma model / suma pomiar | | " + " | ".join(f"{rep[l]['klasy_2018_suma_model_do_pomiaru'][c]:.2f}" for l, _ in var) + " |")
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
