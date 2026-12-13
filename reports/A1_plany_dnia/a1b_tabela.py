"""A1b: tabela przed/po (A1 = plans_a1_N1_10pct, A1b = plans_a1b_N1_10pct): uczniowie wg wieku i grupy szkół, wypełnienie SP/PP, ruchliwość, pary, tryby.
Uruchom: uv run python -W ignore reports/A1_plany_dnia/a1b_tabela.py"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "pipeline")
import day_plans as dp

S = 0.1
out = {}
BD = json.loads(Path(dp.BDL).read_text(encoding="utf-8"))["wiek_P2137"]
for nm, stem in (("A1", "scenarios/lodz/plans_a1_N1_10pct"), ("A1b", "scenarios/lodz/plans_a1b_N1_10pct")):
    per, acts, sch = (pd.read_csv(f"{stem}_dayplans_{x}.csv") for x in ("persons", "acts", "schools"))
    per["g"] = per.school.fillna("").str.extract(r"^(SP|PP|UNI)")[0].fillna("brak")
    per["wiek"] = pd.cut(per.age, [5, 14, 15, 17, 19, 24, 200], labels=["6-14", "15", "16-17", "18-19", "20-24", "25+"])
    tab = pd.crosstab(per.wiek, per.g)
    leg = acts[acts.mode_next.notna()]
    nxt = acts.groupby("person", sort=False).shift(-1).loc[leg.index]
    k = leg.groupby("person").size().reindex(per.person).fillna(0)
    fill = {g: float(per.g.eq(g).sum() / S / sch[sch.g == g].w.sum()) for g in ("SP", "PP", "UNI")}
    ages = per.groupby(pd.cut(per.age, [4, 9, 14, 19, 24, 29, 34, 39, 44, 49, 54, 59, 64, 69, 74, 79, 84, 200])).size() / S
    out[nm] = dict(osoby_100=len(per) / S, ruchliwosc=len(leg) / len(per), bez_podrozy=float((k == 0).mean()), wg_wieku_i_grupy={str(i): r.to_dict() for i, r in (tab / S).round(0).iterrows()},
                   wypelnienie=fill, tryby=leg.mode_next.value_counts(normalize=True).round(4).to_dict(), dom_szkola=int(((leg.cat == "home") & (nxt.cat == "school")).sum() / S),
                   uczniowie_razem=int(per.g.isin(["SP", "PP"]).sum() / S), wiek_5letni={str(i): int(v) for i, v in ages.items()})
bdl = {k: v["wartosci"]["2025"] for k, v in BD.items()}
out["BDL_2025"] = bdl
Path("reports/A1_plany_dnia/a1b_tabela.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=int), encoding="utf-8")
L = ["| | A1 | A1b |", "|---|---|---|"]
for key, f in (("osoby_100", "{:,.0f}"), ("ruchliwosc", "{:.3f}"), ("bez_podrozy", "{:.3f}"), ("dom_szkola", "{:,.0f}"), ("uczniowie_razem", "{:,.0f}")):
    L.append(f"| {key} | {f.format(out['A1'][key])} | {f.format(out['A1b'][key])} |")
for g in ("SP", "PP", "UNI"):
    L.append(f"| wypełnienie {g} (osoby w planach / uczniowie SIO) | {out['A1']['wypelnienie'][g]:.2f} | {out['A1b']['wypelnienie'][g]:.2f} |")
for m in ("car", "pt", "walk", "ride", "bike"):
    L.append(f"| tryb {m} | {out['A1']['tryby'].get(m, 0):.3f} | {out['A1b']['tryby'].get(m, 0):.3f} |")
L += ["", "Osoby ze szkołą wg wieku i grupy (skala 100%):", "", "| wiek | A1 SP | A1 PP | A1 UNI | A1b SP | A1b PP | A1b UNI |", "|---|---|---|---|---|---|---|"]
for w in out["A1"]["wg_wieku_i_grupy"]:
    a, b = out["A1"]["wg_wieku_i_grupy"][w], out["A1b"]["wg_wieku_i_grupy"][w]
    L.append(f"| {w} | {a.get('SP', 0):,.0f} | {a.get('PP', 0):,.0f} | {a.get('UNI', 0):,.0f} | {b.get('SP', 0):,.0f} | {b.get('PP', 0):,.0f} | {b.get('UNI', 0):,.0f} |")
L += ["", "Ludność wg 5-letnich grup (6+ w planach, skala 100%) wobec BDL 2025:", "", "| grupa | A1 | A1b | BDL 2025 |", "|---|---|---|---|"]
for (i, v1), (_, v2), (kb, vb) in zip(out["A1"]["wiek_5letni"].items(), out["A1b"]["wiek_5letni"].items(), list(bdl.items())[:-1]):
    L.append(f"| {i} | {v1:,} | {v2:,} | {kb.replace('P2137 ', '')}: {vb:,} |")
Path("reports/A1_plany_dnia/a1b_tabela.md").write_text("\n".join(L), encoding="utf-8")
print("\n".join(L))
