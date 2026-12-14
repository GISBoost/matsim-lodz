"""A1c: trip lengths of the day plans, distance decay (Lodz 2000, Krakow 2003) vs A1b. usage: uv run python -W ignore reports/A1c_cele/porownanie.py"""
import json, sys
import numpy as np, pandas as pd
F = {"A1b (czas EMP)": "scenarios/lodz/plans_a1b_N1_10pct", "A1c Łódź 2000": "scenarios/lodz/plans_a1c_N1_10pct", "A1c Kraków 2003": "output/tmp/a1c_krakow_10pct"}
D = {}
for n, f in F.items():
    a = pd.read_csv(f + "_dayplans_acts.csv"); p = pd.read_csv(f + "_dayplans_persons.csv").set_index("person")
    q = a.shift(); ok = a.person == q.person
    r = pd.DataFrame(dict(o=q.cat, d=a.cat, km=np.hypot(a.x - q.x, a.y - q.y) / 1000, m=q.mode_next, p=a.person))[ok]
    s = r.p.map(p.school).astype(str).str.extract(r"^(SP|PP|UNI)")[0]
    h = r[r.o == "home"]
    D[n] = {"podróże": len(r), "średnia": r.km.mean(), "mediana": r.km.median(), "< 1 km %": (r.km < 1).mean() * 100, "> 8 km %": (r.km > 8).mean() * 100,
            "dom–praca": h[h.d == "work"].km.mean(), **{f"dom–szkoła {g}": h[(h.d == "school") & (s.loc[h.index] == g)].km.mean() for g in ("SP", "PP", "UNI")},
            **{f"dom–{c}": h[h.d == c].km.mean() for c in ("shop", "service", "leisure", "visit", "health", "escort", "business")}}
T = pd.DataFrame(D).round(1)
open("reports/A1c_cele/porownanie.md", "w", encoding="utf-8", newline="\n").write("| linia prosta [km] | " + " | ".join(T) + " |\n|" + "---|" * (len(T.columns) + 1) + "\n" + "".join(f"| {i} | " + " | ".join((f"{v:.0f}" if i == "podróże" else f"{v:.1f}").replace(".", ",") for v in r) + " |\n" for i, r in T.iterrows()))
print(T.to_string())
