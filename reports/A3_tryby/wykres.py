"""A3 chart: resident trip shares vs target S, by distance band, and last 10 iterations of all-agent shares.
usage: uv run python -I reports/A3_tryby/wykres.py"""
import json, textwrap
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
J = json.load(open("reports/A3_tryby/analyze_a3.json", encoding="utf8"))
ms = pd.read_csv("reports/A3_tryby/modestats.csv", sep=";").set_index("iteration") * 100
BG, FG, GR = "#11161c", "#e6e6e6", "#8892a0"
C = {"car": "#4cc9f0", "ride": "#f72585", "pt": "#ffd166", "walk": "#06d6a0", "bike": "#b388ff"}
N = {"car": "kierowca", "ride": "pasażer", "pt": "komunikacja", "walk": "pieszo", "bike": "rower"}
S = {"car": 42, "ride": 11, "pt": 25, "walk": 18, "bike": 4}
fig, ax = plt.subplots(1, 3, figsize=(16, 6.2), facecolor=BG, gridspec_kw={"width_ratios": [1, 1.5, 1.2]})
for a in ax:
    a.set_facecolor(BG); a.tick_params(colors=FG)
    for s in a.spines.values(): s.set_color(GR)
    a.grid(color=GR, alpha=.2, axis="y")
m = list(S); x = np.arange(len(m)); r = J["residents_modes_pct"]
ax[0].bar(x - .2, [S[k] for k in m], .4, color=GR, label="podział S (cel A4)"); ax[0].bar(x + .2, [r.get(k, 0) for k in m], .4, color=[C[k] for k in m], label="model A3, mieszkańcy")
ax[0].set_xticks(x); ax[0].set_xticklabels([N[k] for k in m], color=FG, fontsize=8); ax[0].set_ylabel("% podróży", color=FG); ax[0].legend(facecolor=BG, edgecolor=GR, labelcolor=FG, fontsize=8)
ax[0].set_title("Mieszkańcy: model vs S", color=FG)
bands = list(J["residents_by_distance_km_pct"]); bot = np.zeros(len(bands))
for k in m:
    v = np.array([J["residents_by_distance_km_pct"][b].get(k, 0) for b in bands]); ax[1].bar(bands, v, bottom=bot, color=C[k], label=N[k]); bot += v
ax[1].set_xlabel("odległość w linii prostej [km]", color=FG); ax[1].set_ylabel("% podróży w przedziale", color=FG); ax[1].legend(facecolor=BG, edgecolor=GR, labelcolor=FG, fontsize=8, ncol=5, loc="lower center")
ax[1].set_title("Mieszkańcy: tryb wg odległości", color=FG)
l = ms.tail(10)
for k in m: ax[2].plot(l.index, l[k], color=C[k], marker="o", ms=3, label=N[k])
ax[2].set_xlabel("iteracja", color=FG); ax[2].set_ylabel("% nóg, wszyscy agenci", color=FG); ax[2].set_title("Ostatnie 10 iteracji", color=FG)
for a in ax:
    a.xaxis.label.set_color(FG); a.yaxis.label.set_color(FG)
d = J["modestats_last10_pp_max_change"]
cap = (f"Jak czytać: lewy – słupki szare = podział docelowy S z planu (42/11/25/18/4), kolorowe = udział podróży mieszkańców Łodzi w modelu po 50 iteracjach (stałe ASC NIE kalibrowane, to A4). "
 f"Środek – każdy słupek to 100% podróży w danym przedziale odległości. Prawy – udziały nóg wszystkich agentów, maks. zmiana w ostatnich 10 iteracjach (pp): " + ", ".join(f"{N[k]} {d[k]:.1f}" for k in m) +
 ". Źródło: run GHA 48991720325 (10%, config_10pct.xml, plany A1 sprzed poprawki uczniów, bez kolei). Skrypt: reports/A3_tryby/wykres.py")
fig.text(.01, .01, textwrap.fill(cap, 215), color=GR, fontsize=7.2, va="bottom")
fig.subplots_adjust(bottom=.18, top=.93, wspace=.22); fig.savefig("reports/A3_tryby/a3_udzialy.png", dpi=150, facecolor=BG)
