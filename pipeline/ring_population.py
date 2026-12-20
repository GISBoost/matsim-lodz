"""D33 krok 1: populacja gmin ŁOM poza Łodzią (ring) dla planów dnia; format jak population_lodz.csv.

Źródła: NSP 2021 ludność wg obwodów (10-letnie grupy, data/raw/gus/ludnosc_rejony_obwody_nsp2021.xlsx), wiek i płeć wewnątrz dekady
oraz prawo jazdy i carAvail jak dla Łodzi (attributes.Attrs; ZAŁOŻENIE: struktura Łodzi, wskaźniki łódzkie), zatrudnienie = losowanie z
wskaźnika NSP wg wieku i płci (emp_rate, miasta Polski; ZAŁOŻENIE). Pracujący dojeżdżający do Łodzi (inbound_by_gmina.csv, agenci c…)
są usuwani z populacji ringu po gminie zamieszkania, żeby nie liczyć ich dwa razy.
Uruchom: uv run python -W ignore pipeline/ring_population.py  ->  scenarios/lodz/demand/population_ring.csv, population_ring.json
"""
import json
import sys
import tomllib
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

from attributes import Attrs, weights

A = tomllib.loads(Path("config/lodz.toml").read_text(encoding="utf-8"))
RING = tuple(p for p in A["area"]["teryt_lom"] if not p.startswith("1061"))
GMINA_ROWS = ("gmina miejska", "gmina wiejska", "gmina miejsko-wiejska")


def ring_decades():
    """obwód -> (gmina, 9 dekad) dla gmin ringu ŁOM."""
    ws = [w for w in openpyxl.load_workbook("data/raw/gus/ludnosc_rejony_obwody_nsp2021.xlsx", read_only=True).worksheets if w.title.endswith("dzkie")][0]
    out, gm, rejon = {}, None, None
    for r in ws.iter_rows(values_only=True):
        if r[3] in GMINA_ROWS or r[3] in ("powiat", "miasto na prawach powiatu"):
            gm = str(r[4]) if r[3] in GMINA_ROWS else None
        elif r[3] == "rejon statystyczny":
            rejon = int(r[4])
        elif r[3] == "obwód spisowy" and gm and gm.startswith(RING):
            out[rejon * 10 + int(r[4])] = (gm, np.array([0.0 if x in (None, "-") else float(x) for x in r[13:22]]))
    return out


def work_od():
    """D36: praca mieszkańców ringu poza Łodzią: gmina -> gmina pracy, udziały (NSP 2021, macierz przepływów; kody 6-cyfrowe, "out" = poza ringiem).
    Własna gmina = pracujący bez dojeżdżających do Łodzi − wyjazdy z macierzy. ZAŁOŻENIE: macierz liczy tylko pracowników najemnych, więc własna gmina jest zawyżona."""
    m = pd.read_excel("data/raw/gus/macierz_przeplywow_nsp2021.xlsx", sheet_name="Macierz przepływów", dtype={0: str, 2: str})
    m.columns = ["home", "home_name", "work", "work_name", "n", "_"]
    m["h"], m["w"], m["n"] = m.home.astype(str).str[:6], m.work.astype(str).str[:6], pd.to_numeric(m.n, errors="coerce").fillna(0)
    pop = pd.read_csv("scenarios/lodz/demand/population_ring.csv", dtype={"gmina": str})
    emp = pop[pop.employed].groupby(pop.gmina.str[:6]).size()
    m = m[m.h.isin(emp.index) & (m.h != m.w) & ~m.w.str.startswith("1061")].copy()
    m["w"] = m.w.where(m.w.isin(emp.index), "out")
    t = m.groupby(["h", "w"]).n.sum().unstack(fill_value=0.0).reindex(index=emp.index, columns=[*emp.index, "out"], fill_value=0.0)
    for g in emp.index:
        t.loc[g, g] = emp[g] - t.loc[g].sum()
    assert (t.to_numpy() >= 0).all()
    t = t.div(t.sum(axis=1), axis=0)
    t.round(6).to_csv("scenarios/lodz/demand/ring_work_od.csv", index_label="home", lineterminator="\n")
    return t, emp


if __name__ == "__main__":
    if sys.argv[1:] == ["work_od"]:
        t, emp = work_od()
        own = sum(t.loc[g, g] * emp[g] for g in emp.index) / emp.sum()
        print(f"ring_work_od: własna gmina {own:.3f}, poza ringiem {(t['out'] * emp).sum() / emp.sum():.3f}")
        sys.exit()
    P = A["plans"]
    at = Attrs(P)
    at.rng = np.random.default_rng(P.get("ring_seed", 33))
    dec = ring_decades()
    rows = []
    for ob, (gm, d) in sorted(dec.items()):
        w = weights(at.kut, d)
        for g in range(9):
            n = int(round(d[g]))
            if n:
                lo, hi = 10 * g, (10 * g + 9 if g < 8 else 90)
                a, s = at._draw(w.loc[lo:hi].reindex(range(91)).fillna(0), n)
                rows += [(ob, gm, int(x), y) for x, y in zip(a, s)]
    pop = pd.DataFrame(rows, columns=["obwod", "gmina", "age", "sex"])
    pop["employed"] = at.rng.random(len(pop)) < np.array([at.emp.at[a, s] for a, s in zip(pop.age, pop.sex)])
    # dojeżdżający do Łodzi (agenci c…) wypadają z populacji ringu; kody gmin miejsko-wiejskich w macierzy GUS kończą się 4/5
    inb = pd.read_csv("scenarios/lodz/demand/inbound_by_gmina.csv", dtype={"home": str})
    inb = inb[inb.home.str.startswith(RING)].groupby(inb.home.str[:6]).n.sum()
    drop, rep_g = [], {}
    for g6, n in inb.items():
        idx = pop.index[(pop.gmina.str[:6] == g6) & pop.employed & (pop.age >= 18)].to_numpy()
        k = min(int(round(n)), len(idx))
        drop += list(at.rng.choice(idx, size=k, replace=False))
        rep_g[g6] = dict(dojezdzajacy=int(n), usunieci=k, pracujacy=len(idx))
    pop = pop.drop(index=drop).reset_index(drop=True)
    lic = np.array([at.lic.at[a, s] for a, s in zip(pop.age, pop.sex)])
    pop["license"] = at.rng.random(len(pop)) < lic
    pop["carAvail"] = np.where(~pop.license, "never", np.where(at.rng.random(len(pop)) < at.carq, "always", "sometimes"))
    pop.insert(0, "person", [f"R{i}" for i in range(len(pop))])
    pop.to_csv("scenarios/lodz/demand/population_ring.csv", index=False, lineterminator="\n")
    rep = dict(obwody=len(dec), gminy=pop.gmina.nunique(), osoby=len(pop), osoby_6plus=int((pop.age >= 6).sum()), pracujacy=int(pop.employed.sum()),
               usunieci_dojezdzajacy=len(drop), nsp_suma=float(sum(d.sum() for _, d in dec.values())), gminy_dojazdy=rep_g)
    Path("scenarios/lodz/demand/population_ring.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    print({k: v for k, v in rep.items() if k != "gminy_dojazdy"})
    assert set(rep_g) and pop.gmina.str.startswith(RING).all()
