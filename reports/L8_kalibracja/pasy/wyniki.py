"""L8 (lanes): variants A / B / B2 vs N1 on the 2018 map sections (przekroje_osmgeom.csv), by lanes and official class, halves FIT / TEST, every seed.
Usage: uv run python -W ignore reports/L8_kalibracja/pasy/wyniki.py -> wyniki.csv, wyniki.png (validation folders of the runs in reports/L8_kalibracja)"""
from pathlib import Path
import matplotlib.pyplot as plt, numpy as np, pandas as pd
R = Path("reports/L8_kalibracja"); D = R / "pasy"
RUNS = {f"{n} s{s}": R / f"walidacja_{d}_s{s}" / "link_volumes.csv.gz" for n, d in (("N1", "v2_N1cv"), ("A", "pasyA"), ("B", "pasyB"), ("B2", "pasyB2")) for s in (4711, 1)}
q = pd.read_csv(D / "przekroje_osmgeom.csv", dtype={"oid": str}); q["part"] = q.oid.map(pd.read_csv("scenarios/lodz/validation/split_2018.csv", dtype=str).set_index("oid").part)
q["pasy"] = q.ppd.map({"1/2": "1 pas", "2/1": "1 pas", "2/2": "2 pasy", "2/3": "3 pasy"}); out = {}
zly = q.ulica.fillna("").str.contains("Pabianicka|Bartoszewskiego|Śmigłego-Rydza|Sikorskiego")
for lab, f in RUNS.items():
    if not f.exists(): print("brak", f); continue
    v = pd.read_csv(f).set_index("link").vol_100pct; m = q.links.map(lambda s: sum(v.get(l, 0) for l in s.split())); r = {}
    for k, w in [("wszystkie", q.sdr > 0), ("FIT", q.part == "fit"), ("TEST", q.part == "test"), ("4 ulice zawyżone", zly)] + [(f"{p} {h}", (q.pasy == p) & (q.part == h.lower())) for p in ("1 pas", "2 pasy", "3 pasy") for h in ("FIT", "TEST")] + [(f"klasa {b}", q.bdot == b) for b in ("A", "GP", "G", "Z")]:
        r[f"iloraz | {k}"] = m[w].sum() / q.sdr[w].sum(); r[f"%RMSE | {k}"] = np.sqrt(((m - q.sdr)[w] ** 2).mean()) / q.sdr[w].mean() * 100
    out[lab] = r
t = pd.DataFrame(out); t = t.sort_index(key=lambda i: i.str[0], kind="stable").round(3); t.to_csv(D / "wyniki.csv", lineterminator="\n"); print(t.round(2).to_string())
plt.style.use("dark_background"); f, ax = plt.subplots(1, 2, figsize=(14, 6.4)); names = list(dict.fromkeys(c.split()[0] for c in t.columns)); col = dict(zip(("N1", "A", "B", "B2"), ("#bab0ac", "#4e79a7", "#f28e2b", "#59a14f")))
for a, pre, keys, ti in ((ax[0], "iloraz", ["1 pas TEST", "2 pasy TEST", "3 pasy TEST", "4 ulice zawyżone"], "Model / pomiar 2018 (suma)"), (ax[1], "%RMSE", ["FIT", "TEST", "1 pas TEST", "2 pasy TEST", "3 pasy TEST"], "%RMSE (FHWA)")):
    for j, n in enumerate(names):
        z = t.loc[[f"{pre} | {k}" for k in keys], [c for c in t.columns if c.split()[0] == n]]; x = np.arange(len(keys)) + (j - (len(names) - 1) / 2) * .2
        a.bar(x, z.mean(axis=1), .18, color=col[n], label=n)
        for i in range(len(keys)): a.plot([x[i]] * z.shape[1], z.iloc[i], "w.", ms=5); a.text(x[i], z.iloc[i].max() * 1.01, f"{z.iloc[i].mean():.2f}" if pre == "iloraz" else f"{z.iloc[i].mean():.1f}", ha="center", va="bottom", fontsize=8)
    a.set_xticks(range(len(keys)), keys); a.set_title(ti); a.legend(frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(.5, -.18))
ax[0].axhline(1, color="white", ls="--", lw=1)
f.text(.01, .01, "Jak czytać: słupek = średnia 2 seedów, białe kropki = poszczególne seedy. Po lewej 1,0 = zgodność z pomiarem; po prawej mniej = lepiej. TEST = połowa przekrojów nieużyta do doboru wartości.\n"
       "N1 = baza, A = przepustowość wg liczby pasów, B = wytyczne wg klasy OSM, B2 = wytyczne wg klasy BDOT10k. Źródło: Mapa akustyczna 2018, runy 10% × 50 it. Skrypt pasy/wyniki.py", fontsize=8.5, color="#cccccc")
plt.tight_layout(rect=(0, .08, 1, 1)); plt.savefig(D / "wyniki.png", dpi=110)
