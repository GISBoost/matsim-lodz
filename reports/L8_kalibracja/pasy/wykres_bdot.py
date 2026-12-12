"""L8 (lanes): OSM type vs official BDOT10k class (km of carriageway in Lodz) and model/count ratio by official class and lanes -> bdot_klasy.png"""
import geopandas as gpd, matplotlib.pyplot as plt, numpy as np, pandas as pd
plt.style.use("dark_background"); D = "reports/L8_kalibracja/pasy/"
X = pd.read_csv(D + "bdot_klasy.csv", low_memory=False); c = gpd.read_file("scenarios/lodz/area/gmina.geojson").geometry.iloc[0]
X = X[np.array([c.contains(p) for p in gpd.points_from_xy(X.x0, X.y0)]) & X.typ.isin(["primary", "secondary", "tertiary"])]
t = X.pivot_table(index="typ", columns="bdot", values="dl", aggfunc="sum", fill_value=0) / 1000; print(t.round(1).to_string())
col = {"GP": "#e15759", "G": "#f28e2b", "Z": "#edc948", "L": "#76b7b2", "D": "#4e79a7", "W": "#9c9c9c"}
f, (a, b) = plt.subplots(1, 2, figsize=(14, 6.6)); left = np.zeros(len(t)); s = t.div(t.sum(1), axis=0) * 100
for k, v in col.items():
    a.barh(s.index, s[k], left=left, color=v, label=k)
    for i, x in enumerate(s[k]):
        if x > 5: a.text(left[i] + x / 2, i, f"{k}\n{x:.0f}%", ha="center", va="center", color="black", fontsize=10)
    left += s[k].to_numpy()
a.set_yticks(range(len(t)), [f"{i}\n({v:.0f} km)" for i, v in t.sum(1).items()]); a.invert_yaxis(); a.set_xlabel("udział długości jezdni [%]"); a.set_title("Klasa OSM a klasa urzędowa z BDOT10k, Łódź"); a.legend(ncol=6, loc="upper center", bbox_to_anchor=(.5, -.1), frameon=False)
q = pd.read_csv(D + "przekroje_osmgeom.csv"); q = q[q.bdot.isin(["GP", "G", "Z"])]
for j, k in enumerate(("GP", "G", "Z")):
    for i, p in enumerate(("1/2", "2/2", "2/3")):
        g = q[(q.bdot == k) & (q.ppd == p)]; r = g.m.sum() / g.sdr.sum(); x = i + (j - 1) * .27
        b.bar(x, r, .25, color=col[k], label=k if not i else None); b.text(x, r + .01, f"{r:.2f}\nn={len(g)}", ha="center", fontsize=9)
b.axhline(1, color="white", lw=1, ls="--"); b.set_xticks(range(3), ["1 pas na kierunek", "2 pasy", "3 pasy"]); b.set_ylim(0, 1.3); b.set_ylabel("model / pomiar 2018 (sumy)"); b.set_title("Błąd modelu: klasa urzędowa i liczba pasów"); b.legend(frameon=False, loc="upper left")
f.text(.01, .01, "Jak czytać: po lewej jeden pasek = jedna klasa OSM, kolory = klasa drogi w BDOT10k (GP główna ruchu przyspieszonego, G główna, Z zbiorcza, L lokalna, D dojazdowa, W wewnętrzna).\nPo prawej słupek = suma natężeń modelu / suma pomiarów na przekrojach (1,0 = zgodność, poniżej model za niski), n = liczba przekrojów.\n"
       "Źródło: BDOT10k OT_SKJZ_L (GUGiK), OSM, Mapa akustyczna 2018, baza N1+CV (2 seedy). Skrypt wykres_bdot.py", fontsize=8.5, color="#cccccc")
plt.tight_layout(rect=(0, .09, 1, 1)); plt.savefig(D + "bdot_klasy.png", dpi=110)
