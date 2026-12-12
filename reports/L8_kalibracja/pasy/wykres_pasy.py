"""L8 (pasy): iloraz model/pomiar 2018 i pomiar na pas wg liczby pasów na kierunek (FIT/TEST) + arkusz ortofoto (kafle z QGIS w katalogu argv[1])."""
import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
plt.style.use("dark_background"); D = "reports/L8_kalibracja/pasy/"
q = pd.read_csv(D + "przekroje_osmgeom.csv", dtype={"oid": str}); part = pd.read_csv("scenarios/lodz/validation/split_2018.csv", dtype=str).set_index("oid").part
q["part"] = q.oid.map(part); q = q[q.ppd.notna() & q.kl.isin(["primary", "secondary", "tertiary"])]; q["pk"] = q.ppd.map({"1/2": "1", "2/1": "1", "2/2": "2", "2/3": "3"}).fillna("4+")
K = ["1", "2", "3", "4+"]; fig, ax = plt.subplots(1, 2, figsize=(14, 6)); C = {"primary": "#c73e1d", "secondary": "#f18f01", "tertiary": "#2e86ab"}
for j, (k, c) in enumerate(C.items()):
    g = q[q.kl == k].groupby("pk").agg(m=("m", "sum"), o=("sdr", "sum"), n=("m", "size")).reindex(K); r = (g.m / g.o).where(g.n >= 20)
    b = ax[0].bar(np.arange(4) + (j - 1) * .26, r, .25, color=c, label=k)
    for x, v, n in zip(np.arange(4) + (j - 1) * .26, r, g.n):
        if v == v: ax[0].text(x, v + .01, f"{v:.2f}\nn={int(n)}", ha="center", fontsize=7.5)
ax[0].axhline(1, color="0.7", ls="--", lw=.8); ax[0].set_ylim(0, 1.6); ax[0].set_ylabel("suma modelu / suma pomiaru 2018"); ax[0].legend(); ax[0].set_title("Zgodność wg liczby pasów na kierunek i klasy OSM")
for j, (p, c) in enumerate((("fit", "#3bb273"), ("test", "#9e9e9e"))):
    g = q[q.part == p].groupby("pk").agg(m=("m", "sum"), o=("sdr", "sum")).reindex(K); r = g.m / g.o; ax[1].bar(np.arange(4) + (j - .5) * .38, r, .36, color=c, label=f"połowa {p.upper()}")
    for x, v in zip(np.arange(4) + (j - .5) * .38, r): ax[1].text(x, v + .01, f"{v:.2f}", ha="center", fontsize=9)
ax[1].axhline(1, color="0.7", ls="--", lw=.8); ax[1].set_ylim(0, 1.6); ax[1].legend(); ax[1].set_title("To samo na dwóch niezależnych połowach przekrojów")
for a in ax: a.set_xticks(range(4), K); a.set_xlabel("pasy na kierunek (OSM)")
fig.text(.01, .01, "Jak czytać: słupek = suma natężeń modelu (baza N1+CV, średnia 2 seedów) / suma natężeń Mapy akustycznej 2018 na przekrojach o danej liczbie pasów; 1,0 = zgodność, "
         "< 1 = model za mało.\nLewy panel: kolor = klasa OSM (słupki z n < 20 pominięte). Prawy: te same dane w podziale na połowy FIT/TEST (bloki 2 km). Skrypt: reports/L8_kalibracja/pasy/wykres_pasy.py.", fontsize=8)
fig.tight_layout(rect=(0, .07, 1, 1)); fig.savefig(D + "pasy_iloraz.png", dpi=120)
R = pd.read_csv(D + "punkty.csv").set_index("id"); fig, ax = plt.subplots(2, 3, figsize=(16, 9.4))
for a, (i, t) in zip(ax.flat, ((3, "zgodne: 3+3"), (7, "zgodne: 3+3"), (9, "zgodne: 3+3"), (10, "cięciwa ~20 m od jezdni"), (15, "3 pasy razem z pasem skrętu"), (19, "buspas liczony jako pas; cięciwa obok jezdni"))):
    a.imshow(plt.imread(f"{sys.argv[1]}/p{i:02d}.png")); a.axis("off"); a.set_title(f"{R.ulica[i]}\n{t}", fontsize=10)
fig.text(.01, .008, "Jak czytać: ortofotomapa GUGiK (Geoportal, WMS HighResolution), kafel 120 x 90 m; czerwone linie = linki modelu (cięciwy między węzłami), żółte liczby = pasy w modelu.\n"
         "Jedna cięciwa = jedna jezdnia. Skrypt: reports/L8_kalibracja/pasy/wykres_pasy.py.", fontsize=8.5)
fig.tight_layout(rect=(0, .05, 1, 1)); fig.savefig(D + "ortofoto.jpg", dpi=100)
