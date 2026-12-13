"""A1: walidacja planów dnia (day_plans = "on") względem GUS Mobilność 2024 (łódzkie), SIO i GBR 2022.

Użycie (zwykle przez validate_plans.py): validate_day_plans.report(path_plans_xml_gz, sample, out_dir) -> dict, zapisuje <out_dir>/a1_walidacja.{json,png}.
Pliki wejściowe: <plans>_dayplans_{acts,persons,schools}.csv z plans.py. Kryteria zaliczenia (docs/projekt/plan_tryby_pt_aktywnosci.md, A1):
ruchliwość 1,84 ± 2%, osoby bez podróży 26,7% ± 1 pp, pary celów ± 1 pp, uczniowie na szkołę r > 0,9; sha256 sprawdza validate_plans.py.
Czas podróży w planie = odległość w linii prostej / prędkość trybu (jak teleportacja w A0), nie wynik symulacji.
"""
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import day_plans as dp

plt.style.use("dark_background")
C = dict(gus="#8aa4c8", model="#f0a35e", ok="#6fd08c", bad="#e05d5d")


def report(path, sample, out_dir):
    stem = str(path).removesuffix(".xml.gz")
    acts = pd.read_csv(stem + "_dayplans_acts.csv")
    per = pd.read_csv(stem + "_dayplans_persons.csv")
    sch = pd.read_csv(stem + "_dayplans_schools.csv")
    g = dp.gus_targets()
    n = len(per)
    nxt = acts.groupby("person", sort=False).shift(-1)
    leg = acts[acts.mode_next.notna()].copy()
    leg["o"], leg["d"] = leg.cat, nxt.loc[leg.index, "cat"]
    leg["dist"] = np.hypot(nxt.loc[leg.index, "x"] - leg.x, nxt.loc[leg.index, "y"] - leg.y)
    leg["min"] = leg.dist / leg.mode_next.map(dp.SPEED) / 60
    legs = len(leg)
    k = leg.groupby("person").size().reindex(per.person).fillna(0).astype(int)
    kd = np.bincount(np.minimum(k, 6), minlength=7) / n
    mob = legs / n
    pair_m = np.array([((leg.o == a) & (leg.d == b)).sum() for a, b in dp.PAIRS]) / legs
    # A1b: cel = GUS w liczbach bezwzględnych sprzed zmiany, ale pary dom-szkoła i liczba podróży z liczby uczniów (raking.json, blok "szkola")
    rk = json.loads(Path(stem + "_dayplans_raking.json").read_text(encoding="utf-8"))
    sk = rk["szkola"]
    ref_total = g["trips_pp"] + 2 * sk["zmiana_podrozy_do_szkoly_na_osobe"]
    pair_abs = g["pair"].copy()
    pair_abs[1] = (g["pair"][1] / g["dest"]["school"]) * (sk["uczniowie_jadacy"] * sk["podrozy_do_szkoly_na_ucznia"] / sk["N"] + sk["adult_school_old"] / sk["N_old"])   # udział dojazdów ze szkołą z domu jak GUS (0,99)
    pair_g = pair_abs / ref_total
    k0_ref = next(c["cel"] for c in rk["ograniczenia"] if c["nazwa"] == "k=0")
    other_m, other_g = 1 - pair_m.sum(), 1 - pair_g.sum()
    tcls = np.bincount(np.searchsorted(dp.EDGES_T, leg["min"].to_numpy(), side="left"), minlength=12) / legs
    tg = g["time"] / g["trips_pp"]
    # szkoły: liczba przydzielonych osób / sample vs uczniowie
    sr = {}
    for grp in ("SP", "PP", "UNI"):
        S = sch[sch.g == grp].reset_index(drop=True)
        cnt = per.school.value_counts()
        m = np.array([cnt.get(f"{grp}{j}", 0) for j in range(len(S))]) / sample
        sr[grp] = dict(n_szkol=len(S), max_wypelnienie=float((m / S.w).max()), wypelnienie=float(m.sum() / S.w.sum()), r=float(np.corrcoef(m, S.w)[0, 1]) if len(S) > 2 and m.std() > 0 else float("nan"), uczniowie_model=float(m.sum()), uczniowie_sio=float(S.w.sum()),
                       sc=(m, S.w.to_numpy()))
    allm = np.concatenate([sr[x]["sc"][0] for x in ("SP", "PP")]); allw = np.concatenate([sr[x]["sc"][1] for x in ("SP", "PP")])
    r_all = float(np.corrcoef(allm, allw)[0, 1])
    # godziny wyjazdu z domu: dom -> praca i dom -> pozostałe vs GBR 2022
    first = leg[(leg.o == "home")]
    hours = lambda df: df.end_s / 3600
    prof = {"praca": pd.read_csv("config/departure_home_work_gbr2022.csv"), "inne": pd.read_csv("config/departure_home_inne_gbr2022.csv")}
    sel = {"praca": first[first.d == "work"], "inne": first[~first.d.isin(["work", "school"])]}
    dep = {}
    for key in prof:
        pf = prof[key]
        edges = [*pf.from_h, pf.to_h.iloc[-1]]
        mh = np.histogram(np.clip(hours(sel[key]), edges[0], edges[-1] - 1e-9), bins=edges)[0]
        mh = mh / mh.sum()
        gb = (pf.share_pct / pf.share_pct.sum()).to_numpy()
        dep[key] = dict(tv=float(0.5 * np.abs(mh - gb).sum()), model=mh, gbr=gb, edges=edges, mediana_model_h=float(hours(sel[key]).median()))
    car_child = int(((leg.mode_next == "car") & leg.person.isin(per.person[per.age < 18])).sum())
    car_never = int(((leg.mode_next == "car") & leg.person.isin(per.person[per.carAvail == "never"])).sum())
    modes = leg.mode_next.value_counts(normalize=True).round(4).to_dict()
    closed = bool((acts.groupby("person").cat.agg(["first", "last"]).eval("first == 'home' and last == 'home'")).all())
    crit = dict(
        ruchliwosc=dict(model=mob, gus=g["trips_pp"], blad_pct=100 * (mob / g["trips_pp"] - 1), cel_a1b=ref_total, blad_wzgl_celu_a1b_pct=100 * (mob / ref_total - 1),
                        ok=abs(mob / ref_total - 1) <= 0.02, ok_wzgledem_gus_1844=abs(mob / g["trips_pp"] - 1) <= 0.02),
        bez_podrozy=dict(model=float(kd[0]), gus=float(g["k"][0]), blad_pp=100 * (kd[0] - g["k"][0]), cel_a1b=float(k0_ref), blad_pp_celu_a1b=100 * (kd[0] - k0_ref),
                         ok=abs(kd[0] - k0_ref) <= 0.01, ok_wzgledem_gus=abs(kd[0] - g["k"][0]) <= 0.01),
        pary=dict(max_blad_pp=float(100 * np.abs(pair_m - pair_g).max()), ok=bool(np.abs(pair_m - pair_g).max() <= 0.01)),
        uczniowie_r=dict(SP=sr["SP"]["r"], PP=sr["PP"]["r"], UNI=sr["UNI"]["r"], SP_PP=r_all, ok=bool(sr["SP"]["r"] > 0.9 and sr["PP"]["r"] > 0.9), uwaga="kryterium liczone osobno dla SP i PP; UNI poza kryterium (waga uczelni = BDL P3226, tylko mieszkańcy w planach)"))
    rep = dict(osoby=n, nogi=legs, kryteria=crit, k=dict(model=kd.round(4).tolist(), gus=g["k"].round(4).tolist()),
               pary=[dict(para=f"{a}-{b}", model=float(m), gus=float(x)) for (a, b), m, x in zip(dp.PAIRS, pair_m, pair_g)] + [dict(para="pozostałe", model=float(other_m), gus=float(other_g))],
               czas=dict(model=tcls.round(4).tolist(), gus=tg.round(4).tolist(), mediana_min=float(leg["min"].median()), srednia_min=float(leg["min"].mean()),
                         tv=float(0.5 * np.abs(tcls - tg).sum())),
               szkoly={x: {k_: v for k_, v in sr[x].items() if k_ != "sc"} | dict(r=sr[x]["r"]) for x in sr},
               godziny=dict(praca=dict(tv=dep["praca"]["tv"], mediana_h=dep["praca"]["mediana_model_h"]), inne=dict(tv=dep["inne"]["tv"], mediana_h=dep["inne"]["mediana_model_h"])),
               tryby=modes, auto_dzieci=car_child, auto_carAvail_never=car_never, lancuchy_zamkniete=bool(closed),
               odleglosc_mediana_km=float(leg.dist.median() / 1000), wykluczeni_wyjezdzajacy=None)
    rep["ok"] = bool(all(c["ok"] for c in crit.values()) and car_child == 0 and car_never == 0 and closed)
    # wykres
    fig, ax = plt.subplots(2, 3, figsize=(17, 9.6), facecolor="#14161a")
    a = ax[0, 0]; x = np.arange(7)
    a.bar(x - .2, g["k"] * 100, .4, color=C["gus"], label="GUS tabl. 4"); a.bar(x + .2, kd * 100, .4, color=C["model"], label="plany")
    a.set_xticks(x, ["0", "1", "2", "3", "4", "5", "6+"]); a.set_title(f"osoby wg liczby podróży [%]\nruchliwość {mob:.3f} (GUS {g['trips_pp']:.3f}, cel A1b {ref_total:.3f})\nbez podróży {kd[0]*100:.1f}% (GUS {g['k'][0]*100:.1f}%, cel A1b {k0_ref*100:.1f}%)", fontsize=9)
    a = ax[0, 1]; lab = [f"{p['para']}" for p in rep["pary"]]; x = np.arange(len(lab))
    a.barh(x - .2, [p["gus"] * 100 for p in rep["pary"]], .4, color=C["gus"], label="cel A1b (GUS tabl. 10, szkoła z BDL/SIO)"); a.barh(x + .2, [p["model"] * 100 for p in rep["pary"]], .4, color=C["model"], label="plany")
    a.set_yticks(x, lab, fontsize=7); a.invert_yaxis(); a.set_title(f"pary celów, udział w podróżach [%] \n(maks. różnica {crit['pary']['max_blad_pp']:.2f} pp)", fontsize=9)
    a = ax[0, 2]; x = np.arange(12)
    a.bar(x - .2, tg * 100, .4, color=C["gus"], label="GUS tabl. 11"); a.bar(x + .2, tcls * 100, .4, color=C["model"], label="plany (odległość / prędkość)")
    a.set_xticks(x, ["1-5", "6-10", "11-15", "16-20", "21-25", "26-30", "31-40", "41-50", "51-60", "61-90", "91-120", ">120"], fontsize=7, rotation=45)
    a.set_title(f"czas podróży [min], udział podróży [%] (TV = {rep['czas']['tv']:.3f})", fontsize=9)
    for j, key in enumerate(("praca", "inne")):
        a = ax[1, j]; d = dep[key]; x = np.arange(len(d["gbr"]))
        a.bar(x - .2, d["gbr"] * 100, .4, color=C["gus"], label="GBR 2022 rys. 46"); a.bar(x + .2, d["model"] * 100, .4, color=C["model"], label="plany")
        a.set_xticks(x, [f"{int(f)}-{int(t)}" for f, t in zip(d["edges"][:-1], d["edges"][1:])], fontsize=6, rotation=60)
        a.set_title(f"wyjazd z domu → {'praca' if key == 'praca' else 'cele inne niż praca i szkoła'}, godzina [%] (TV = {d['tv']:.2f})", fontsize=9)
    a = ax[1, 2]
    for grp, col in (("SP", C["gus"]), ("PP", C["model"])):
        m, w = sr[grp]["sc"]; a.scatter(w, m, s=14, color=col, alpha=.8, label=f"{grp} (r = {sr[grp]['r']:.3f})")
    mx = max(allw.max(), allm.max()); a.plot([0, mx], [0, mx], color="#888", lw=.8)
    a.set_xlabel("uczniowie wg SIO 30.09.2025", fontsize=8); a.set_ylabel("uczniowie w planach / próbka", fontsize=8)
    a.set_title(f"uczniowie na szkołę, r(SP+PP) = {r_all:.3f}", fontsize=9)
    for a in ax.flat:
        a.legend(fontsize=7, frameon=False); a.set_facecolor("#14161a"); a.grid(alpha=.15)
    fig.suptitle(f"A1b: plany dnia mieszkańców Łodzi, próbka {sample:.0%} ({n} osób, {legs} podróży) | {'ZALICZONE' if rep['ok'] else 'KRYTERIA NIE SPEŁNIONE'}", fontsize=12)
    fig.text(0.01, 0.005, "Jak czytać: niebieskie słupki = dane (GUS Mobilność 2024 łódzkie, GBR Gdańsk 2022, SIO 2025), pomarańczowe = plany. Czas podróży w planie = odległość w linii prostej / prędkość trybu (nie wynik symulacji).\n"
             "Punkty w prawym dolnym panelu: jedna szkoła, przekątna = zgodność; pojemność szkół (SIO) ogranicza przydział, więc r wynika częściowo z konstrukcji; wypełnienie < 100%, bo w planach brak przyjezdnych spoza Łodzi i uczniów nieobecnych.\n"
             "Źródła: EMP 2019 przeważone do GUS; skrypt: pipeline/validate_day_plans.py", fontsize=7.5, color="#aaa")
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    out = Path(out_dir)
    fig.savefig(out / "a1_walidacja.png", dpi=125, facecolor="#14161a")
    (out / "a1_walidacja.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    return rep
