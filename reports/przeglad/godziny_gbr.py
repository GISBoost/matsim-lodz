"""Departure hour of ALL residents' trips (all modes) vs GBR Gdansk 2022 Fig. 43 "Ogolem" (config/departure_all_gbr2022.csv), variants C4b..a1f.
Simulated (output_trips of the last iteration, persons dp*) where a run exists, else the plans (<plans>_dayplans_acts.csv, end of activity = departure).
  uv run python -I reports/przeglad/godziny_gbr.py   -> reports/przeglad/godziny_gbr/godziny_gbr.{json,png}
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path("reports/przeglad/godziny_gbr")
SRC = {"C4b": ("run", "output/c4r_c4b/a5-run-s4711/asc_S2_confirm_s4711"), "a1d": ("run", "output/a1d_run/a5-run-s4711/asc_S2_confirm_s4711"),
       "a1e": ("run", "output/a1e_run/a5-run-s4711/asc_S2_confirm_s4711"), "a1f": ("plans", "scenarios/lodz/plans_a1f_N1_10pct")}
pf = pd.read_csv("config/departure_all_gbr2022.csv")
E = [*pf.from_h, 24]
gbr = (pf.share_pct / pf.share_pct.sum()).to_numpy()


def hours(kind, p):
    if kind == "run":
        t = pd.read_csv(Path(p) / "output_trips.csv.zst", sep=";", usecols=["person", "dep_time"])
        return pd.to_timedelta(t.dep_time[t.person.str.startswith("dp")]).dt.total_seconds() / 3600
    a = pd.read_csv(f"{p}_dayplans_acts.csv").sort_values(["person", "seq"])
    last = a.groupby("person").seq.transform("max")
    return a.end_s[a.seq < last] / 3600   # every activity but the last ends with a trip


rep = {"gbr": dict(od=pf.from_h.tolist(), pct=(100 * gbr).round(2).tolist())}
for n, (k, p) in SRC.items():
    h = hours(k, p)
    m = np.histogram(np.clip(h, 0, 23.99), bins=E)[0] / len(h)
    rep[n] = dict(zrodlo=k, n=int(len(h)), pct=(100 * m).round(2).tolist(), tv=round(float(0.5 * np.abs(m - gbr).sum()), 3),
                  poludnie_10_14_pct=round(float(100 * m[6:10].sum()), 1), szczyt_rano_7_8_pct=round(float(100 * m[3]), 1),
                  pop_15_17_pct=round(float(100 * m[11:13].sum()), 1), pop_17_19_pct=round(float(100 * m[13:15].sum()), 1), noc_20_6_pct=round(float(100 * (m[0] + m[1] + m[-1])), 1))
g = dict(poludnie_10_14_pct=round(100 * gbr[6:10].sum(), 1), szczyt_rano_7_8_pct=round(100 * gbr[3], 1), pop_15_17_pct=round(100 * gbr[11:13].sum(), 1),
         pop_17_19_pct=round(100 * gbr[13:15].sum(), 1), noc_20_6_pct=round(100 * (gbr[0] + gbr[1] + gbr[-1]), 1))
rep["gbr"].update(g)
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "godziny_gbr.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
for n in rep:
    print(n, {k: v for k, v in rep[n].items() if k not in ("pct", "od")})

plt.style.use("dark_background")
fig, ax = plt.subplots(figsize=(12, 5.4))
x = np.arange(len(pf))
ax.bar(x, 100 * gbr, 0.8, color="#555", label="GBR Gdańsk 2022, Rys. 43 (wszystkie podróże)")
for n, st in zip(SRC, ("--", "-", "-", "-")):
    ax.plot(x, rep[n]["pct"], st, marker="o", ms=3, label=f"{n} ({'symulacja' if rep[n]['zrodlo'] == 'run' else 'plany'}), TV {rep[n]['tv']:.2f}")
ax.set_xticks(x, [f"{a}-{b}" for a, b in zip(pf.from_h, pf.to_h)], rotation=45, fontsize=8)
ax.set_ylabel("% podróży mieszkańców"); ax.set_xlabel("godzina rozpoczęcia podróży"); ax.legend(fontsize=8)
ax.set_title("Godzina rozpoczęcia podróży mieszkańców Łodzi (wszystkie cele i tryby) wobec GBR Gdańsk 2022", fontsize=10)
fig.text(0.01, 0.01, "Jak czytać: szare słupki = GBR Gdańsk 2022, Rys. 43 „ogółem” (wektor z PDF, pipeline/digitize_gbr46.py; ZAŁOŻENIE: Gdańsk ≈ Łódź); linie = model: C4b, a1d i a1e z ostatniej iteracji MATSim\n"
         "(seed 4711, osoby dp), a1f z planów (koniec aktywności = wyjazd). TV = połowa sumy różnic udziałów (0 = identyczne). Skrypt: reports/przeglad/godziny_gbr.py",
         fontsize=7.5, color="#aaa")
fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(OUT / "godziny_gbr.png", dpi=130)
