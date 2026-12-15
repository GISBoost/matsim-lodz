"""A4 chart: calibration rounds, final shares vs target S2, mode by distance and by purpose (two seeds averaged).
usage: uv run python -I reports/A4_asc/wykres.py [<dir/> <gha run id>]"""
import json, sys, textwrap
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R, RUN = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("reports/A4_asc/", "49166911681")  # A1c C3 reuses it
J = [json.load(open(f"{R}analyze_confirm_s{s}.json", encoding="utf8")) for s in (4711, 1)]
h = pd.read_csv(R + "history.csv"); r = h[h.tag.str.match(r"r\d")]
BG, FG, GR = "#11161c", "#e6e6e6", "#8892a0"
C = {"car": "#4cc9f0", "ride": "#f72585", "pt": "#ffd166", "walk": "#06d6a0", "bike": "#b388ff"}
N = {"car": "kierowca", "ride": "pasażer", "pt": "komunikacja", "walk": "pieszo", "bike": "rower"}
S = {"car": 46, "ride": 12, "pt": 20, "walk": 16, "bike": 6}
P = {"work": "praca", "education": "nauka", "shop": "zakupy", "escort": "podwoż.", "visit": "odwiedz.", "leisure": "rekreacja", "health": "zdrowie", "service": "usługi"}
fig, axs = plt.subplots(2, 2, figsize=(14.5, 10), facecolor=BG); ax = axs.ravel(); m = list(S)
for a in ax:
    a.set_facecolor(BG); a.tick_params(colors=FG); a.grid(color=GR, alpha=.2, axis="y")
    for s in a.spines.values(): s.set_color(GR)
for k in m:
    ax[0].plot(range(1, len(r) + 1), r["share_" + k], color=C[k], marker="o", ms=4, label=N[k]); ax[0].axhline(S[k], color=C[k], ls="--", lw=.8, alpha=.7)
ax[0].set_title("Kolejne rundy dopasowania"); ax[0].set_xlabel("runda (50 iteracji)"); ax[0].set_ylabel("% podróży mieszkańców"); ax[0].set_ylim(0, 50)
x = np.arange(5)
ax[1].bar(x - .27, [S[k] for k in m], .26, color=GR, label="cel S2")
for i, (j, s) in enumerate(zip(J, (4711, 1))):
    b = ax[1].bar(x + .27 * i, [j["residents_modes_pct"][k] for k in m], .26, color=[C[k] for k in m], alpha=1 - .35 * i, label=f"model, seed {s}")
    ax[1].bar_label(b, fmt="%.1f", color=FG, fontsize=8)
ax[1].set_xticks(x, [N[k] for k in m]); ax[1].set_title("Wynik kontrolny wobec celu S2"); ax[1].set_ylabel("% podróży mieszkańców")
for a, key, names, t in ((ax[2], "residents_by_distance_km_pct", None, "Tryb wg odległości (niedopasowywany)"), (ax[3], "residents_by_end_activity_pct", P, "Tryb wg celu podróży (niedopasowywany)")):
    g = list(names or J[0][key]); bot = np.zeros(len(g))
    for k in m:
        v = np.array([np.mean([j[key][q].get(k, 0) for j in J]) for q in g]); a.bar(range(len(g)), v, bottom=bot, color=C[k]); bot += v
    a.set_xticks(range(len(g)), [(names[q] if names else q + " km") + f"\nn={J[0][key][q]['n']}" for q in g], fontsize=8); a.set_title(t); a.set_ylabel("% podróży w grupie")
for a in ax:
    a.title.set_color(FG); a.xaxis.label.set_color(FG); a.yaxis.label.set_color(FG)
for a in ax[:2]: a.legend(facecolor=BG, edgecolor=GR, labelcolor=FG, fontsize=8)
cap = ("Jak czytać: lewy górny – linie = udziały w kolejnych rundach, przerywane = cel S2 (46/12/20/16/6, ZAŁOŻENIE D16). Prawy górny – szare = cel, kolorowe = dwa przebiegi kontrolne ze stałymi "
       "zamrożonymi po rundzie 8. Dół – każdy słupek to 100% podróży w grupie, średnia 2 seedów, kolory jak wyżej; n = liczba podróży w próbce 10%; odległość w linii prostej. Dolnych wykresów nie dopasowywano i nie ma do nich pomiaru z Łodzi. "
       f"Źródło: run GHA {RUN}. Skrypt: reports/A4_asc/wykres.py")
fig.tight_layout(rect=(0, .07, 1, 1)); fig.text(.01, .01, textwrap.fill(cap, 200), color=GR, fontsize=8, va="bottom")
fig.savefig(R + ("a4_asc.png" if len(sys.argv) < 3 else "asc.png"), dpi=130, facecolor=BG)
