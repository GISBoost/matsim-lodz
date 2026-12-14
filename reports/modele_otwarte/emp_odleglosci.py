"""EMP 2019 (cities 200k-2M, weekdays) trip distances and door-to-door speeds vs Lodz plans A1b/A1c. Run from the repo root:
  uv run python -W ignore reports/modele_otwarte/emp_odleglosci.py"""
import sys, tomllib, zipfile
import numpy as np, pandas as pd
sys.path.insert(0, "pipeline")
import day_plans as D
P = tomllib.load(open("config/lodz.toml", "rb")); P = P.get("plans", P); P.setdefault("emp_tuu", 7)
ind, t, st = D.emp_pool(P)
x = pd.read_csv(zipfile.ZipFile(D.EMP).open("k_deploc_public_V2.csv"), sep=";", encoding="latin-1", low_memory=False, usecols=["IDENT_IND", "num_dep", "MDISTTOT_fin", "POND_JOUR"])
t = t.merge(x, on=["IDENT_IND", "num_dep"]); t["km"] = pd.to_numeric(t.MDISTTOT_fin, errors="coerce"); t = t[(t.km > 0) & (t.DUREE > 0)]
t["w"] = t.POND_JOUR.fillna(0); t["purp"] = np.where(t.o == "home", t.d, np.where(t.d == "home", t.o, "nhb"))
wm = lambda g, c: np.average(g[c], weights=g.w)
def wq(g, q):
    s = g.sort_values("km"); c = s.w.cumsum() / s.w.sum(); return s.km[c >= q].iloc[0]
print("EMP trips", len(t), st)
DET = 1.35
def plans(f):
    a = pd.read_csv(f"scenarios/lodz/plans_{f}_N1_10pct_dayplans_acts.csv"); b = a.shift(-1); m = a.person == b.person
    r = pd.DataFrame(dict(o=a.cat, d=b.cat, km=np.hypot(a.x - b.x, a.y - b.y) / 1000 * DET, mode=a.mode_next))[m]
    r["purp"] = np.where(r.o == "home", r.d, np.where(r.d == "home", r.o, "nhb")); return r
A, B = plans("a1b"), plans("a1c")
rows = [("wszystkie", t, A, B)] + [(p, t[t.purp == p], A[A.purp == p], B[B.purp == p]) for p in ("work", "school", "shop", "service", "visit", "leisure", "escort", "health", "business", "nhb")]
print(f"\n| cel (dom-X, km po drodze) | EMP n | EMP mediana | EMP średnia | A1b mediana | A1b średnia | A1c mediana | A1c średnia |\n|---|---|---|---|---|---|---|---|")
for n, e, a, b in rows: print(f"| {n} | {len(e)} | {wq(e, .5):.1f} | {wm(e, 'km'):.1f} | {a.km.median():.1f} | {a.km.mean():.1f} | {b.km.median():.1f} | {b.km.mean():.1f} |")
print("\n| klasa km | EMP % | A1b % | A1c % |\n|---|---|---|---|")
E = [0, 1, 2, 5, 10, 20, 1e9]
for lo, hi in zip(E[:-1], E[1:]):
    print(f"| {lo:g}-{hi:g} | {100 * t.w[(t.km > lo) & (t.km <= hi)].sum() / t.w.sum():.1f} | {100 * ((A.km > lo) & (A.km <= hi)).mean():.1f} | {100 * ((B.km > lo) & (B.km <= hi)).mean():.1f} |")
print("\n| tryb | EMP udział % | EMP mediana km | EMP średnia km | EMP prędkość km/h (suma km / suma czasu) | mediana min |\n|---|---|---|---|---|---|")
for m, g in t.groupby("mode"):
    d = g.sort_values("DUREE"); c = d.w.cumsum() / d.w.sum()
    print(f"| {m} | {100 * g.w.sum() / t.w.sum():.1f} | {wq(g, .5):.1f} | {wm(g, 'km'):.1f} | {(g.km * g.w).sum() / (g.DUREE * g.w).sum() * 60:.1f} | {d.DUREE[c >= .5].iloc[0]:.0f} |")
