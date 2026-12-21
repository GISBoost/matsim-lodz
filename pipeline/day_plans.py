"""A1: pełne plany dnia mieszkańców Łodzi (opcja day_plans = "on" w config/lodz.toml; "off" = dotychczasowe plany bajt w bajt).

Wzorce dnia: dzienniczki EMP 2019 (data/raw/dzienniczki/emp-2019.zip; dni robocze poza wakacjami szkolnymi; miasta 200 tys.-2 mln, TUU2017_RES = 7;
tylko podróże lokalne, mobloc = 1; dni zamknięte w domu), przeważone jednym rakingiem (wykładnicza korekta wag, dual L-BFGS z lekką regularyzacją)
do GUS Mobilność 2024, łódzkie: tabl. 4 (liczba podróży na osobę), tabl. 8 i 9 (cele początkowe i końcowe), tabl. 10 (pary celów), tabl. 11 (czas trwania)
oraz do struktury ludności Łodzi (wiek × praca × płeć, population_lodz.csv). Losowanie wzorca: systematyczne PPS w warstwie wiek × praca × płeć.
Cele: praca/służbowe = budynki pracy OSM (jak plans.py), zakupy = sklepy OSM (errands.osm_pool), usługi, zdrowie, rekreacja, odwiedziny, podwożenie = BDOT10k
(funkcje jak errands.py), szkoła = pojemność wg SIO (pipeline/szkoly.py), odległość = czas EMP × prędkość trybu (log-normalne jądro wokół odległości docelowej).
A1c (day_dest = "gravity", docs/projekt/plan_a1c_cele.md): waga celu = atrakcyjność × L^b · exp(c·L) (Rudnicki 2014, osobno praca, szkoła, pozostałe z domu, nie z domu);
praca i szkoła liczone od domu, z wyrównaniem liczby miejsc (więzy po obu stronach, balance). "emp_time" = poprzednia metoda (A1b bajt w bajt).
Uruchom samodzielnie (uv run python -W ignore pipeline/day_plans.py): wypisuje dopasowanie raking (reports/A1_plany_dnia/raking.json).
"""
from read_cache import cached
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import logsumexp

EMP = "data/raw/dzienniczki/emp-2019.zip"
GUS = "data/raw/gus_transport/mobilnosc_transportowa_ludnosci_w_polsce_w_2024_r._tablice.xlsx"
CATS = ["home", "work", "school", "business", "shop", "service", "visit", "leisure", "escort", "health"]
# ZAŁOŻENIE: kody celu EMP 2019 (MMOTIFDES) bez słownika w paczce; przypisanie z profilu kodu (wiek, godzina, czas pobytu, udział pracujących, dni robocze):
# 9.1/9.2 = praca (99% pracujących, 330/170 min), 1.4 = szkoła (77% nieletnich, 275 min), 9.3 = uczelnia (215 min), 9.4/9.5 = sprawy służbowe,
# 2.x = zakupy (krótkie, emeryci), 4.1 = usługi/urzędy, 3.1 = zdrowie, 6.x i 1.5 = podwożenie (pobyt ~5 min), 5.x i 7.1 i 1.3 = odwiedziny, reszta 7.x = rekreacja
CODE = {1.1: "home", 1.2: "home", 9.1: "work", 9.2: "work", 1.4: "school", 9.3: "school", 9.4: "business", 9.5: "business", 8.4: "business",
        2.1: "shop", 2.2: "shop", 4.1: "service", 3.1: "health", 6.1: "escort", 6.2: "escort", 6.3: "escort", 6.4: "escort", 1.5: "escort", 7.7: "escort",
        5.1: "visit", 5.2: "visit", 7.1: "visit", 1.3: "visit"}
BANDS = ["Moins de 18 ans", "De 18 à 25 ans", "De 25 à 34 ans", "De 35 à 49 ans", "De 50 à 64 ans", "De 65 à 74 ans", "75 ans et plus"]
EDGES_T = [5, 10, 15, 20, 25, 30, 40, 50, 60, 90, 120]   # klasy czasu GUS tabl. 11 [min], ostatnia > 120
SPEED = {"walk": 1.23 / 1.25, "bike": 3.14 / 1.35, "car": 8.33 / 1.3, "ride": 8.33 / 1.3, "pt": 15 / 3.6}  # m/s w linii prostej, jak A0 (beeline 1,25/1,35/1,3); pt: ZAŁOŻENIE 15 km/h
PAIRS = [("home", "work"), ("home", "school"), ("home", "shop"), ("home", "service"), ("home", "visit"), ("home", "leisure"), ("home", "escort"),
         ("home", "health"), ("escort", "work"), ("work", "home")]


def band_of(age):
    return np.select([age < 18, age < 25, age < 35, age < 50, age < 65, age < 75], range(6), 6)


def gus_targets():
    """Łódzkie, na osobę (baza: tabl. 4 'Ogółem' = osoby): udziały k podróży, średnie liczby podróży wg celu początkowego, końcowego, par i klas czasu."""
    def row(sheet):
        d = pd.read_excel(GUS, sheet_name=sheet, header=None)
        return np.r_[np.nan, d[d[0] == "Łódzkie"].iloc[0, 1:].astype(float).to_numpy()]  # indeks = numer kolumny arkusza (0 = nazwa)
    r4, r8, r9, r10, r11 = (row(f"Tabl. {n}") for n in (4, 8, 9, 10, 11))
    persons, trips = r4[1], r8[1]
    cat9 = lambda r: dict(home=r[2], work=r[3], school=r[4], business=r[5], shop=r[6] + r[7], service=r[8], visit=r[9], leisure=r[10], escort=r[11], health=r[12])
    pair = [r10[2], r10[3], r10[4] + r10[5], r10[6], r10[7], r10[8], r10[9], r10[10], r10[11], r10[12]]
    k = np.r_[r4[2], r4[3], r4[4], r4[5], r4[6], r4[7], r4[8]] / persons   # 0,1,2,3,4,5,6+ podróży
    return dict(persons=persons, trips=trips, trips_pp=trips / persons, k=k, orig={c: v / persons for c, v in cat9(r8).items()},
                dest={c: v / persons for c, v in cat9(r9).items()}, pair=np.array(pair) / persons, time=r11[2:14] / persons)


def emp_pool(P):
    """Osoby EMP z wektorami cech i listą podróży. Zwraca (persons, trips)."""
    z = zipfile.ZipFile(EMP)
    rd = lambda n, cols: pd.read_csv(z.open(n), sep=";", low_memory=False, encoding="latin-1", usecols=cols)
    men = rd("tcm_men_public_V2.csv", ["ident_men", "TUU2017_RES"])
    men = men[men.TUU2017_RES == P["emp_tuu"]]
    ind = rd("tcm_ind_public_V2.csv", ["ident_ind", "ident_men", "SEXE", "tr_age"]).merge(
        rd("k_individu_public_V2.csv", ["IDENT_IND", "pond_indC", "TRAVAILLE"]), left_on="ident_ind", right_on="IDENT_IND")
    ind = ind[ind.ident_men.isin(men.ident_men)].copy()
    ind["band"] = ind.tr_age.map({b: i for i, b in enumerate(BANDS)})
    ind["emp"] = (ind.TRAVAILLE == 1) & (ind.band > 0)
    ind["sex"] = np.where(ind.SEXE == 1, "M", "K")   # SEXE 1 = homme; K = kobieta (kodowanie population_lodz.csv)
    dep = rd("k_deploc_public_V2.csv", ["IDENT_IND", "num_dep", "mobloc", "TYPEJOUR", "VAC_SCOL", "MORIHDEP", "MMOTIFDES", "DUREE", "mtp"])
    dep = dep[dep.IDENT_IND.isin(ind.IDENT_IND)]
    bad = set(dep.IDENT_IND[dep.mobloc != 1])                                   # dzień z podróżą nielokalną: poza zakresem
    wk = dep.groupby("IDENT_IND").apply(lambda g: bool((g.TYPEJOUR == 1).all() and (g.VAC_SCOL == 0).all()), include_groups=False)
    trips_all = dep.dropna(subset=["DUREE", "mtp", "MMOTIFDES"]).sort_values(["IDENT_IND", "num_dep"])
    nan = set(dep.IDENT_IND) - set(trips_all.IDENT_IND) | set(dep.IDENT_IND[dep[["DUREE", "mtp", "MMOTIFDES"]].isna().any(axis=1)])
    t = trips_all[~trips_all.IDENT_IND.isin(bad | nan)].copy()
    t["d"] = t.MMOTIFDES.map(CODE).fillna("leisure")
    t["o"] = t.groupby("IDENT_IND").d.shift(1).fillna("home")
    t["dep_s"] = pd.to_timedelta(t.MORIHDEP).dt.total_seconds()
    major, minor = t.mtp.astype(int), ((t.mtp % 1) * 10).round().astype(int)
    t["mode"] = np.select([major == 1, major == 2, (major == 3) & (minor == 1), major == 3, major == 4, major.isin([5, 6])], ["walk", "bike", "car", "ride", "car", "pt"], "walk")
    last_home = t.groupby("IDENT_IND").d.last() == "home"
    keep_t = set(last_home.index[last_home]) & set(wk.index[wk])
    t = t[t.IDENT_IND.isin(keep_t)]
    zero = ind[~ind.IDENT_IND.isin(dep.IDENT_IND)].IDENT_IND                    # brak wierszy = zero podróży (dzień roboczy nieznany: zakładamy roboczy)
    ind = ind[ind.IDENT_IND.isin(set(t.IDENT_IND) | set(zero))].reset_index(drop=True)
    ind["pid"] = ind.IDENT_IND
    stats = dict(osoby_miasta=len(men) and int(ind.shape[0]), dni_odrzucone_nielokalne=len(bad), dni_odrzucone_nan=len(nan), zero_podrozy=int(ind.pid.isin(zero).sum()))
    return ind, t, stats


def features(ind, t, strata_keys):
    """Macierz cech osoby × ograniczenia: [warstwy | k | cele końcowe | początkowe | pary | czas]."""
    n, row = len(ind), pd.Series(np.arange(len(ind)), ind.pid)
    r = t.IDENT_IND.map(row).to_numpy()
    k = np.bincount(r, minlength=n)
    K = np.zeros((n, 7)); K[np.arange(n), np.minimum(k, 6)] = 1
    D, O = np.zeros((n, 10)), np.zeros((n, 10))
    ci = {c: i for i, c in enumerate(CATS)}
    np.add.at(D, (r, t.d.map(ci).to_numpy()), 1); np.add.at(O, (r, t.o.map(ci).to_numpy()), 1)
    Pp = np.zeros((n, len(PAIRS)))
    for j, (a, b) in enumerate(PAIRS):
        np.add.at(Pp[:, j], r[((t.o == a) & (t.d == b)).to_numpy()], 1)
        if (a, b) == ("home", "shop"):
            pass
    T = np.zeros((n, 12)); np.add.at(T, (r, np.searchsorted(EDGES_T, t.DUREE.to_numpy(), side="left")), 1)
    S = np.zeros((n, len(strata_keys)))
    sk = {s: i for i, s in enumerate(strata_keys)}
    for i, (b, e, s, c) in enumerate(zip(ind.band, ind.emp, ind.sex, ind.sch)):
        S[i, sk[(int(b), bool(e), s, bool(c))]] = 1
    return S, K, D, O, Pp, T


def tilt(A, b, w0, mu=1e-3):
    """Raking: wagi w_i ∝ w0_i exp(λ·a_i/b), E_w[a/b] = 1 (dual wypukły, L-BFGS, regularyzacja μ/2 |λ|²). Zwraca wagi (suma 1)."""
    X = A / b
    w0 = w0 / w0.sum()
    lw0 = np.log(w0)

    def f(lam):
        s = lw0 + X @ lam
        lse = logsumexp(s)
        g = np.exp(s - lse) @ X - 1 + mu * lam
        return lse - lam.sum() + mu / 2 * lam @ lam, g
    res = minimize(f, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B", options=dict(maxiter=5000, ftol=1e-14, gtol=1e-9))
    s = lw0 + X @ res.x
    return np.exp(s - logsumexp(s)), res


AGE_GROUPS = [("5-9", 5, 9), ("10-14", 10, 14), ("15-19", 15, 19), ("20-24", 20, 24), ("25-29", 25, 29), ("30-34", 30, 34), ("35-39", 35, 39), ("40-44", 40, 44),
              ("45-49", 45, 49), ("50-54", 50, 54), ("55-59", 55, 59), ("60-64", 60, 64), ("65-69", 65, 69), ("70-74", 70, 74), ("75-79", 75, 79),
              ("80-84", 80, 84), ("85+", 85, 200)]
BDL = "data/raw/g_atrybuty/bdl_a1b_lodz.json"


def age_weights(full):
    """A1b: waga osoby = BDL 2025 (P2137, grupa 5-letnia) / liczba osób modelu w grupie; rozkład roczników wewnątrz grupy z NSP 2021 (population_lodz.csv)."""
    bdl = json.loads(Path(BDL).read_text(encoding="utf-8"))["wiek_P2137"]
    wa = pd.Series(np.nan, index=full.index)
    for k, lo, hi in AGE_GROUPS:
        m = (full.age >= lo) & (full.age <= hi)
        wa[m] = bdl[f"P2137 {k}"]["wartosci"]["2025"] / m.sum()
    return wa


def school_numbers(P):
    """Uczniowie (młodzież) mieszkający w Łodzi = uczniowie szkół (SIO 30.09.2025, bez dorosłych i oddz. przedszk.) - przyjeżdżający + wyjeżdżający (BDL P4621, P4622, 2024)."""
    s = pd.read_csv(P["day_schools"])
    if P.get("day_ring") is True:  # D33: gminy ŁOM poza Łodzią; ZAŁOŻENIE: uczniowie-mieszkańcy = uczniowie szkół gminy (bez danych o dojazdach uczniów)
        return dict(SP=float(s.uczniowie[s.grupa == "SP"].sum()), PP=float(s.uczniowie[s.grupa == "PP"].sum()), incoming_SP=0, incoming_PP=0)
    b = json.loads(Path(BDL).read_text(encoding="utf-8"))["inne"]
    v = lambda k: b[k]["wartosci"]["2024"]
    sp = s.uczniowie[s.grupa == "SP"].sum() - v("P4621 uczniowie szkół podstawowych przyjeżdżający") + v("P4621 uczniowie szkół podstawowych wyjeżdżający")
    pp = s.uczniowie[s.grupa == "PP"].sum() - v("P4622 uczniowie szkół ponadpodstawowych przyjeżdżający") + v("P4622 uczniowie szkół ponadpodstawowych wyjeżdżający")
    return dict(SP=float(sp), PP=float(pp), incoming_SP=v("P4621 uczniowie szkół podstawowych przyjeżdżający"), incoming_PP=v("P4622 uczniowie szkół ponadpodstawowych przyjeżdżający"))


def pupil_prob(P, pop):
    """Prawdopodobieństwo bycia w szkole w dniu modelu wg wieku: SP = wiek 6-14, PP = 15-19 (15-latki w klasie 1 PP wg wieku 31.12.2025, patrz raport):
    pi = frekwencja × uczniowie-mieszkańcy / ludność grupy wieku (wagi BDL). Zwraca (pi po osobach, informacje)."""
    n = school_numbers(P)
    sp, pp = (pop.age >= 6) & (pop.age <= 14), (pop.age >= 15) & (pop.age <= 19)
    c_sp, c_pp = pop.wa[sp].sum(), pop.wa[pp].sum()
    pi_sp, pi_pp = P["day_attendance"] * n["SP"] / c_sp, P["day_attendance"] * n["PP"] / c_pp
    info = dict(n, ludnosc_6_14=float(c_sp), ludnosc_15_19=float(c_pp), pi_SP=float(pi_sp), pi_PP=float(pi_pp), frekwencja=P["day_attendance"])
    assert pi_sp <= 1 and pi_pp <= 1, info
    return np.where(sp, pi_sp, np.where(pp, pi_pp, 0.0)), info


def stratum(age, employed, sch):
    """Klucz warstwy wzorca (pasmo EMP, praca, szkoła): uczeń 18-19 lat (PP) ma wzorzec ucznia (pasmo 0), ZAŁOŻENIE: EMP nie rozdziela 18-19 od 18-25."""
    band = np.where(sch & (age >= 18), 0, band_of(age))
    return band, (employed & (age >= 18) & ~sch)


def fit(P, pop, verbose=False):
    """Raking wag EMP do GUS i struktury ludności Łodzi (A1b). pop: osoby 6+ bez wyjeżdżających, kolumny age, sex, employed, wa (waga wieku BDL), pi (P szkoły).
    Cele GUS dla szkoły wynikają z liczby uczniów (warstwa 'sch'), reszta par/celów w liczbach bezwzględnych sprzed zmiany (day_n_old osób)."""
    ind, t, stats = emp_pool(P)
    ind["sch"] = (ind.band == 0) & ind.IDENT_IND.isin(set(t.IDENT_IND[t.d == "school"]))
    both = pd.concat([pop.assign(sch=True, w=pop.wa * pop.pi), pop.assign(sch=False, w=pop.wa * (1 - pop.pi))])
    both = both[both.w > 0].copy()
    both["pband"], both["emp"] = stratum(both.age.to_numpy(), both.employed.to_numpy(), both.sch.to_numpy())
    N = both.w.sum()
    sh = both.groupby(["pband", "emp", "sex", "sch"]).w.sum() / N
    keys = sorted(set(sh.index) | set(zip(ind.band.astype(int), ind.emp.astype(bool), ind.sex, ind.sch.astype(bool))), key=str)
    keys = [(int(b), bool(e), s, bool(c)) for b, e, s, c in keys]
    S, K, D, O, Pp, T = features(ind, t, keys)
    g = gus_targets()
    f = 1.0   # pozostałe cele GUS: stawki na osobę bez zmian (liczby bezwzględne rosną z ludnością); zmienia się tylko szkoła
    n0 = P["day_n_old"]
    sch_n = both.w[both.sch].sum()
    es = t[t.d == "school"].merge(ind[["pid", "sch", "pond_indC"]], left_on="IDENT_IND", right_on="pid")
    es = es[es.sch]
    tps = es.groupby("IDENT_IND").size().mean()              # podróży do szkoły na ucznia w EMP (do szkoły, nie licząc powrotów)
    dp = sch_n / N - P["day_child_old_persons"] / n0          # zmiana udziału osób ze szkołą (na osobę) względem A1
    dt = sch_n * tps / N - P["day_child_old_trips"] / n0     # zmiana liczby podróży do szkoły na osobę
    tcl = np.bincount(np.searchsorted(EDGES_T, es.DUREE.to_numpy(), side="left"), weights=es.pond_indC.to_numpy(), minlength=12)
    tcl = tcl / tcl.sum()
    k_t = g["k"].copy(); k_t[0] -= dp; k_t[2] += dp  # ZAŁOŻENIE: nowi uczniowie to dotąd osoby bez podróży (0 -> 2 podróże)
    o_t, d_t = {c: v * f for c, v in g["orig"].items()}, {c: v * f for c, v in g["dest"].items()}
    o_t["home"] += dt; d_t["home"] += dt
    pair_t = g["pair"] * f
    time_t = g["time"] * f + 2 * dt * tcl
    tgt_S = np.array([sh.get(k, 0.0) for k in keys])
    use = (tgt_S > 0) & (S.sum(0) > 0)
    cons = [("warstwa " + str(k), S[:, i], tgt_S[i]) for i, k in enumerate(keys) if use[i]]
    cons += [(f"k={j}{'+' if j == 6 else ''}", K[:, j], k_t[j]) for j in range(7)]
    sch_i = ind.sch.to_numpy()
    cons += [("cel " + c, D[:, i], d_t[c]) for i, c in enumerate(CATS) if c != "school"]
    cons += [("cel szkoła (dorośli, poza warstwą ucznia)", D[:, CATS.index("school")] * ~sch_i, P["day_adult_school_old"] / n0)]
    cons += [("pocz. " + c, O[:, i], o_t[c]) for i, c in enumerate(CATS) if c not in ("home", "school")] + [("pocz. home", O[:, 0], o_t["home"])]
    cons += [(f"para {a}-{b}", Pp[:, j], pair_t[j]) for j, (a, b) in enumerate(PAIRS) if b != "school"]
    cons += [(f"czas kl.{j}", T[:, j], time_t[j]) for j in range(12)]
    if P.get("day_dep_rake", "off") in ("gbr", "gbr_inne", "gbr_pd"):
        # D24: home -> work departure hour as raking target (GBR Gdańsk 2022, config departure_profile); EMP peaks an hour late (przeglad 2026-12-16).
        # Classes from 11 h merged (each < 1%); home -> other purposes not raked (conflicts with GUS pairs, no convergence).
        pf = pd.read_csv(P["departure_profile"])
        pf = pf.assign(k=np.minimum(np.arange(len(pf)), int((pf.from_h < 11).sum()))).groupby("k").agg(
            from_h=("from_h", "min"), to_h=("to_h", "max"), share_pct=("share_pct", "sum"))
        hw = ((t.o == "home") & (t.d == "work")).to_numpy()
        rr = t.IDENT_IND.map(pd.Series(np.arange(len(ind)), ind.pid)).to_numpy()[hw]
        ci = np.clip(np.searchsorted(pf.from_h.to_numpy(), t.dep_s.to_numpy()[hw] / 3600, side="right") - 1, 0, len(pf) - 1)
        H = np.zeros((len(ind), len(pf))); np.add.at(H, (rr, ci), 1)
        sh = (pf.share_pct / pf.share_pct.sum()).to_numpy()
        cons += [(f"godz. dom-praca {a}-{b}", H[:, j], pair_t[0] * sh[j]) for j, (a, b) in enumerate(zip(pf.from_h, pf.to_h))]
    if P.get("day_dep_rake", "off") in ("gbr_inne", "gbr_pd"):
        # D25: home -> other purposes (not work / school) departure hour in coarse classes day_dep_inne_classes (GBR errand_departure); EMP has a
        # French lunch gap at 11-13 h (przeglad 2026-12-16). 17 classes do not converge with the GUS pairs, 5 do. Total = GUS home -> other pairs.
        E = np.array(P["day_dep_inne_classes"], float)
        pf = pd.read_csv(P["errand_departure"])
        shi = np.bincount(np.clip(np.searchsorted(E, pf.from_h.to_numpy(), side="right") - 1, 0, len(E) - 1), weights=pf.share_pct.to_numpy(), minlength=len(E))
        hi = ((t.o == "home") & ~t.d.isin(["work", "school", "home"])).to_numpy()
        rr = t.IDENT_IND.map(pd.Series(np.arange(len(ind)), ind.pid)).to_numpy()[hi]
        ci = np.clip(np.searchsorted(E, t.dep_s.to_numpy()[hi] / 3600, side="right") - 1, 0, len(E) - 1)
        H = np.zeros((len(ind), len(E))); np.add.at(H, (rr, ci), 1)
        tot = sum(pair_t[j] for j, (a, b) in enumerate(PAIRS) if a == "home" and b not in ("work", "school", "home"))
        cons += [(f"godz. dom-inne od {E[j]:g}", H[:, j], tot * shi[j] / shi.sum()) for j in range(len(E))]
    if P.get("day_dep_rake", "off") == "gbr_pd":
        # D26: work -> home departure hour (GBR Fig. 46 "praca - dom", config/departure_work_home_gbr2022.csv, pipeline/digitize_gbr46.py) in classes
        # day_dep_pd_classes; EMP returns at lunch and at 18-19 h (TV 0.31 in a1d), GBR peaks at 16 h. Total = GUS pair work -> home.
        E = np.array(P["day_dep_pd_classes"], float)
        pf = pd.read_csv(P["work_home_departure"])
        shp = np.bincount(np.clip(np.searchsorted(E, pf.from_h.to_numpy(), side="right") - 1, 0, len(E) - 1), weights=pf.share_pct.to_numpy(), minlength=len(E))
        hi = ((t.o == "work") & (t.d == "home")).to_numpy()
        rr = t.IDENT_IND.map(pd.Series(np.arange(len(ind)), ind.pid)).to_numpy()[hi]
        ci = np.clip(np.searchsorted(E, t.dep_s.to_numpy()[hi] / 3600, side="right") - 1, 0, len(E) - 1)
        H = np.zeros((len(ind), len(E))); np.add.at(H, (rr, ci), 1)
        cons += [(f"godz. praca-dom od {E[j]:g}", H[:, j], pair_t[PAIRS.index(("work", "home"))] * shp[j] / shp.sum()) for j in range(len(E))]
    A = np.column_stack([c[1] for c in cons]); b = np.array([c[2] for c in cons])
    w, res = tilt(A, b, ind.pond_indC.to_numpy(), P.get("rake_ridge", 1e-3))
    got = w @ A
    rep = dict(emp=stats | dict(osoby=len(ind), podroze=len(t)), ograniczenia=[dict(nazwa=n, cel=float(x), emp_bez_wag=float(np.average(c, weights=ind.pond_indC)), po_wagach=float(y))
                                                                         for (n, c, _), x, y in zip(cons, b, got)],
               efektywna_liczba_osob=float(1 / (w ** 2).sum()), zbieznosc=bool(res.success), max_wzgledny_blad=float(np.abs(got / b - 1).max()),
               szkola=dict(N=float(N), N_old=P["day_n_old"], adult_school_old=P["day_adult_school_old"], f=f, uczniowie_jadacy=float(sch_n), zmiana_udzialu_uczniow_na_osobe=float(dp), zmiana_podrozy_do_szkoly_na_osobe=float(dt), podrozy_do_szkoly_na_ucznia=float(tps)))
    return dict(ind=ind, t=t, w=w, report=rep, keys=keys)


if __name__ == "__main__":
    import tomllib
    P = tomllib.loads(Path("config/lodz.toml").read_text(encoding="utf-8"))["plans"]
    pop = pd.read_csv("scenarios/lodz/demand/population_lodz.csv")
    pop["wa"] = age_weights(pop)
    pop = pop[pop.age >= 6].copy()
    pop["pi"], _ = pupil_prob(P, pop)
    r = fit(P, pop)["report"]
    Path("reports/A1_plany_dnia").mkdir(exist_ok=True)
    Path("reports/A1_plany_dnia/raking.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in r.items() if k != "ograniczenia"}, ensure_ascii=False))
    for c in r["ograniczenia"]:
        print(f"{c['nazwa']:<26} cel {c['cel']:.4f}  EMP {c['emp_bez_wag']:.4f}  po wagach {c['po_wagach']:.4f}")


# --- cele i plany -----------------------------------------------------------------------------------------------------------------------
TYPE = dict(home="home", work="work", business="work", school="education", shop="shop", service="service", visit="visit", leisure="leisure", escort="escort",
            health="health")


def decay(d_m, bc, P):
    """Funkcja odległości L^b · exp(c·L); L = linia prosta [m] × day_detour, w km, najmniej day_min_km."""
    L = np.maximum(d_m / 1000 * P["day_detour"], P["day_min_km"])
    return L ** bc[0] * np.exp(bc[1] * L)


def balance(ox, oy, x, y, w, bc, P, iters=100):
    """Więzy po obu stronach: czynniki celów, przy których oczekiwana liczba osób w celu jest proporcjonalna do atrakcyjności w; zwraca też udział osób nie na miejscu."""
    F = decay(np.hypot(x[None, :] - np.asarray(ox)[:, None], y[None, :] - np.asarray(oy)[:, None]), bc, P)
    target, bal = w / w.sum() * len(F), np.ones(len(w))
    for _ in range(iters):
        q = w * bal
        got = q * ((1.0 / (F @ q)) @ F)  # D30: same as (F / (F @ q)[:, None]).sum(0) without a persons × cells temporary
        bal *= np.divide(target, got, out=np.ones(len(w)), where=got > 0)
    return bal, float(np.abs(got - target).sum() / len(F) / 2)


class Pool:
    """Cele na siatce 300 m: wybór komórki ∝ waga × log-normalne jądro wokół odległości docelowej, potem budynek ∝ waga."""

    def __init__(self, x, y, w, cell=300.0):
        x, y, w = (np.asarray(a, float) for a in (x, y, w))
        key = (np.floor(x / cell).astype(np.int64) * 100003 + np.floor(y / cell).astype(np.int64))
        order = np.argsort(key, kind="stable")
        uk, start = np.unique(key[order], return_index=True)
        self.x, self.y, self.w = x, y, w
        self.members = np.split(order, start[1:])
        self.cw = np.array([w[m].sum() for m in self.members])
        self.cx = np.array([(x[m] * w[m]).sum() / w[m].sum() for m in self.members])
        self.cy = np.array([(y[m] * w[m]).sum() / w[m].sum() for m in self.members])

    def pick(self, ox, oy, dt, rng, sigma=0.3):
        d = np.hypot(self.cx - ox, self.cy - oy) + 100.0
        p = self.cw * np.exp(-0.5 * (np.log(d / max(dt, 150.0)) / sigma) ** 2)
        if not p.sum() > 1e-300:
            c = int(np.abs(np.log(d / max(dt, 150.0))).argmin())
        else:
            c = rng.choice(len(p), p=p / p.sum())
        return self._building(c, rng)

    def _building(self, c, rng):
        m = self.members[c]
        j = m[rng.choice(len(m), p=self.w[m] / self.w[m].sum())]
        return self.x[j], self.y[j]

    def pick_gravity(self, ox, oy, bc, P, rng, bal=1.0):
        p = self.cw * bal * decay(np.hypot(self.cx - ox, self.cy - oy), bc, P)
        return self._building(rng.choice(len(p), p=p / p.sum()), rng)


def _pools(P, work_b, gmina, dest=None):
    import geopandas as gpd
    import pyogrio
    import errands
    bd = cached(pyogrio.read_dataframe, P["home_bdot"], encoding="utf-8", columns=["KATEGORIAISTNIENIA", "PRZEWAZAJACAFUNKCJABUDYNKU"])
    bd = bd[bd.KATEGORIAISTNIENIA == "eksploatowany"].copy()
    bd["pt"] = bd.geometry.representative_point()
    bd = bd[bd.pt.within(gmina if dest is None else dest)].copy()   # D38: dest = area of non-work destinations (whole network area)
    bd["area_m2"] = bd.geometry.area
    xy = lambda df: (np.array([q.x for q in df.pt]), np.array([q.y for q in df.pt]), df.area_m2.to_numpy())
    by = lambda funcs: bd[bd.PRZEWAZAJACAFUNKCJABUDYNKU.isin(funcs)]
    pools = dict(work=Pool(*xy(work_b)), business=Pool(*xy(work_b)),
                 shop_c=Pool(*xy(errands.osm_pool("c", bd, P))), shop_s=Pool(*xy(errands.osm_pool("s", bd, P))),
                 service=Pool(*xy(by(errands.TYPES["u"][2]))), health=Pool(*xy(by(errands.OTHER["h"][2]))),
                 visit=Pool(*xy(by(errands.OTHER["v"][2]))), leisure=Pool(*xy(by(errands.OTHER["l"][2]))),
                 escort=Pool(*xy(by(errands.OTHER["p"][2]))))
    uni = by(["szkoła wyższa"])
    return pools, bd, uni if dest is None else uni[uni.pt.within(gmina)]   # D38: universities stay in the home area


def _schools(P, bd_uni):
    """Szkoły i uczelnie z wagami (liczba uczniów); grupy SP, PP, UNI (policealne i branżowe II stopnia z SIO + uczelnie BDOT ze studentami = day_students_total)."""
    s = pd.read_csv(P["day_schools"])
    s = s[s.tier != "brak"].copy()
    s["g"] = s.grupa.replace({"DOR": "UNI", "ADU": "UNI"})
    u = pd.DataFrame(dict(x=[q.x for q in bd_uni.pt], y=[q.y for q in bd_uni.pt], w=bd_uni.area_m2.to_numpy(), g="UNI"))
    u["w"] *= P["day_students_total"] / u.w.sum()
    return pd.concat([s.rename(columns={"uczniowie": "w"})[["x", "y", "w", "g"]], u], ignore_index=True)


def pick_mode(m, d, can_drive, age, u):
    """Tryb startowy: tryb z EMP skorygowany o dostępność auta i odległość (d = linia prosta [m]). ZAŁOŻENIE: progi jak w opisie raportu A1."""
    if m == "car" and not can_drive:   # ZAŁOŻENIE: dzieci jako pasażerowie, dorośli bez auta po połowie pasażer / komunikacja (u = losowanie 0..1)
        m = "ride" if (age < 18 or u < 0.5) else "pt"
    if m in ("car", "ride") and d < 600:
        m = "walk"
    if m == "walk" and 1.25 * d > 3500:
        m = "bike" if (age < 65 and 1.35 * d < 8000) else "pt"
    if m == "bike" and 1.35 * d > 12000:
        m = "pt"
    return m


def draw(P, home_point, work_b, gmina, report=None, dest=None):
    """Plany dnia: zwraca (persons, acts). home_point(obwod, rng) -> (x, y, hid) z plans.py; work_b = budynki pracy OSM w Łodzi (pt, area_m2)."""
    rng = np.random.default_rng(P["day_seed"])
    RING = P.get("day_ring") is True  # D33 (plans.py sets True only for the ring call; config "on"/"off" is a string): populacja gmin ŁOM poza Łodzią (ring_population.py; dojeżdżający do Łodzi już usunięci)
    pop = pd.read_csv(P.get("day_pop", "scenarios/lodz/demand/population_lodz.csv"))
    pop["wa"] = 1.0 if RING else age_weights(pop)      # A1b: wiek wg BDL 2025 (5-letnie grupy), przed odjęciem wyjeżdżających; ring: NSP 2021 bez przeważenia
    pop = pop[pop.age >= 6].reset_index(drop=True)
    ob = pd.read_csv("scenarios/lodz/demand/workers_by_obwod.csv")
    outb = pd.read_csv("scenarios/lodz/demand/outbound_by_gmina.csv")
    p_out = 0.0 if RING else outb.n.sum() / (ob[f"work_in_city_{P['variant']}"].sum() + outb.n.sum())   # udział pracujących mieszkańców z pracą poza Łodzią (agenci kind=outbound)
    emp = np.flatnonzero(pop.employed.to_numpy())
    drop = emp[rng.random(len(emp)) < p_out] if p_out else emp[:0]
    pop = pop.drop(index=drop).reset_index(drop=True)
    if RING:  # D36: gmina pracy z macierzy NSP 2021 (ring_population.py work_od), budynek grawitacyjnie wewnątrz gminy; pracujący poza ringiem jak p_out Łodzi (ruch przez granicę jest w tle)
        OD = pd.read_csv("scenarios/lodz/demand/ring_work_od.csv", dtype={"home": str}).set_index("home")
        g6 = pop.gmina.astype(str).str[:6].to_numpy()
        pop["wg"] = ""
        for g in OD.index:
            i = np.flatnonzero((g6 == g) & pop.employed.to_numpy())
            pop.loc[i, "wg"] = rng.choice(OD.columns.to_numpy(), size=len(i), p=OD.loc[g].to_numpy() / OD.loc[g].sum())
        pop = pop[pop.wg != "out"].reset_index(drop=True)
        wpool = {g: Pool([q.x for q in d.pt], [q.y for q in d.pt], d.area_m2) for g, d in work_b.groupby("g6")}
        assert set(OD.index) <= set(wpool), set(OD.index) - set(wpool)
    pop["pi"], school_info = pupil_prob(P, pop)
    F = fit(P, pop)
    ind, t, w, keys = F["ind"], F["t"], F["w"], F["keys"]
    pop["key0"] = list(zip(band_of(pop.age.to_numpy()).astype(int), (pop.employed & (pop.age >= 18)).astype(bool), pop.sex))
    # próbka: systematyczne PPS (waga wieku BDL) w warstwach (pasmo, praca, płeć); liczność = suma wag × sample, największe reszty
    ex = pop.groupby("key0").wa.sum() * P["sample"]
    n_s = np.floor(ex).astype(int)
    rest = (ex - n_s).sort_values(ascending=False, kind="stable")
    n_s[rest.index[:round(ex.sum()) - n_s.sum()]] += 1
    chosen = []
    for k, n in n_s.items():
        idx = rng.permutation(pop.index[pop.key0 == k].to_numpy())
        c = np.cumsum(pop.wa[idx].to_numpy())
        pts = (rng.random() + np.arange(n)) * c[-1] / n
        chosen.append(idx[np.minimum(np.searchsorted(c, pts), len(idx) - 1)])
    persons = pop.loc[np.sort(np.concatenate(chosen))].reset_index(drop=True)
    persons["sch"] = rng.random(len(persons)) < persons.pi        # uczeń SP/PP w dniu modelu (frekwencja wliczona w pi)
    pb, pe = stratum(persons.age.to_numpy(), persons.employed.to_numpy(), persons.sch.to_numpy())
    persons["key"] = list(zip(pb.astype(int), pe.astype(bool), persons.sex, persons.sch.astype(bool)))
    # wzorce: systematyczne PPS w warstwie, fallback: bez płci, potem tylko (pasmo, szkoła)
    emp_key = list(zip(ind.band.astype(int), ind.emp.astype(bool), ind.sex, ind.sch.astype(bool)))
    pat = np.zeros(len(persons), int)
    for k, g in persons.groupby("key"):
        cand = [i for i, kk in enumerate(emp_key) if kk == k]
        if len(cand) < 1:
            cand = [i for i, kk in enumerate(emp_key) if kk[0] == k[0] and kk[1] == k[1] and kk[3] == k[3]]
        if len(cand) < 1:
            cand = [i for i, kk in enumerate(emp_key) if kk[0] == k[0] and kk[3] == k[3]]
        cand = np.array(cand)
        c = np.cumsum(w[cand])
        u = (rng.random() + np.arange(len(g))) / len(g) * c[-1]
        pick = cand[np.minimum(np.searchsorted(c, u), len(cand) - 1)]
        pat[g.index.to_numpy()] = rng.permutation(pick)
    persons["emp_pid"] = ind.pid.to_numpy()[pat]
    trips = {pid: g for pid, g in t.groupby("IDENT_IND")}
    trips_tup = {}  # D30: rows as tuples once, not tr.itertuples() per person
    for pid, g in trips.items():
        trips_tup[pid] = list(g.itertuples())
    EP, AGE, SCH = persons.emp_pid.to_numpy(), persons.age.to_numpy(), persons.sch.to_numpy()
    # domy
    hp = [home_point(int(o), rng) for o in persons.obwod]
    persons["hx"], persons["hy"], persons["hid"] = [a[0] for a in hp], [a[1] for a in hp], [a[2] for a in hp]
    # szkoły: przydział z pojemnością (waga = liczba uczniów), jądro wokół odległości z czasu EMP
    pools, bd, bd_uni = _pools(P, work_b, gmina, dest)
    GRAV = P["day_dest"] == "gravity"
    assert GRAV or P["day_dest"] == "emp_time", P["day_dest"]
    BC = P["day_decay_" + P["day_decay_set"]]
    if GRAV:
        has_work = {pid: bool((g.d == "work").any()) for pid, g in trips.items()}
        jobs = [i for i in range(len(persons)) if has_work.get(EP[i], False)]
        bal, miss = balance(persons.hx[jobs], persons.hy[jobs], pools["work"].cx, pools["work"].cy, pools["work"].cw, BC["work"], P)
        print(f"cele: gravity {P['day_decay_set']}, praca: {len(jobs)} osób, niewyrównane miejsca {miss:.2%}")
    sch = _schools(P, bd_uni)
    # A1b: grupa szkoły: uczeń w dniu modelu (sch) wg wieku 6-14 = SP, 15-19 = PP; pozostali ze szkołą w wzorcu (dorośli, policealne, uczelnie, szkoły dla dorosłych) = UNI
    grp = lambda i: ("SP" if AGE[i] <= 14 else "PP") if SCH[i] else "UNI"
    has_school = {pid: bool((g.d == "school").any()) for pid, g in trips.items()}
    school_of = {}
    for g in ("SP", "PP", "UNI"):
        who = [i for i in range(len(persons)) if grp(i) == g and has_school.get(EP[i], False)]
        S = sch[sch.g == g].reset_index(drop=True)
        cap = S.w.to_numpy() * P["sample"]   # A1b: pojemność = uczniowie wg SIO (bezwzględnie), wypełnienie < 100% bo brak przyjezdnych i frekwencja
        rem = cap.copy()
        SX, SY, HX, HY = S.x.to_numpy(), S.y.to_numpy(), persons.hx.to_numpy(), persons.hy.to_numpy()
        sbal = balance(persons.hx[who], persons.hy[who], S.x.to_numpy(), S.y.to_numpy(), S.w.to_numpy(), BC["school"], P)[0] if GRAV else None
        for i in rng.permutation(who):
            tr = trips[persons.emp_pid[i]]
            first = tr[tr.d == "school"].iloc[0]
            dt = first.DUREE * 60 * SPEED[first["mode"]]
            d = np.hypot(SX - HX[i], SY - HY[i]) + 100
            ker = decay(d - 100, BC["school"], P) if GRAV else np.exp(-0.5 * (np.log(d / max(dt, 150.0)) / 0.5) ** 2)
            p = np.where(rem > 0, cap * sbal if GRAV else rem, 0.0) * ker   # A1b: twarda pojemność (szkoła z rem <= 0 jest pełna); gdy jądro nie sięga wolnych szkół: najbliższa wolna
            if not p.sum() > 1e-300:
                p = np.where(rem > 0, 1.0, 0.0) / d if (rem > 0).any() else cap * ker + 1e-12
            j = rng.choice(len(S), p=p / p.sum())
            rem[j] -= 1
            school_of[i] = (S.x[j], S.y[j], f"{g}{j}")
    # plany
    rows, prow = [], []
    for i, r in enumerate(persons.itertuples(index=False)):  # D30: was iterrows (index == position after reset_index)
        can_drive = r.age >= 18 and bool(r.license) and r.carAvail != "never"
        home = (r.hx, r.hy)
        acts = [("home", home[0], home[1], np.nan, None)]  # (kategoria, x, y, odjazd [s], tryb następnej nogi)
        tr = trips.get(r.emp_pid)
        work_xy = None
        if tr is not None:
            shift = rng.uniform(-600, 600)
            cur, prev_dep, prev_T = home, 0.0, 0.0
            modes, dists, deps = [], [], []
            for tp in trips_tup[r.emp_pid]:
                if tp.d == "home":
                    xy = home
                elif tp.d == "school":
                    xy = school_of[i][:2]
                else:
                    dt = tp.DUREE * 60 * SPEED[tp.mode]
                    if tp.d == "work":
                        if work_xy is None:
                            work_xy = wpool[r.wg].pick_gravity(*home, BC["work"], P, rng) if RING and r.wg else pools["work"].pick_gravity(*home, BC["work"], P, rng, bal) if GRAV else pools["work"].pick(*cur, dt, rng)
                        xy = work_xy
                    else:
                        pool = pools[("shop_c" if rng.random() < P["day_shop_c_share"] else "shop_s") if tp.d == "shop" else tp.d]
                        xy = pool.pick_gravity(*cur, BC["other" if cur == home else "nhb"], P, rng) if GRAV else pool.pick(*cur, dt, rng)
                d = float(np.hypot(xy[0] - cur[0], xy[1] - cur[1]))
                m = pick_mode(tp.mode, d, can_drive, r.age, rng.random())
                T = d / SPEED[m] if d > 0 else 0.0
                dep = max(tp.dep_s + shift, prev_dep + prev_T + 120.0)
                modes.append(m); dists.append(d); deps.append(dep)
                acts.append((tp.d, xy[0], xy[1], np.nan, None))
                cur, prev_dep, prev_T = xy, dep, T
            # łańcuchowość: w objeździe z domu auto lub rower obejmuje wszystkie nogi (poza krótkimi pieszymi)
            start = 0
            for q in range(len(modes)):
                if acts[q + 1][0] != "home":
                    continue
                seg = range(start, q + 1)
                tm = "car" if any(modes[j] == "car" for j in seg) else ("bike" if any(modes[j] == "bike" for j in seg) else None)
                if tm:
                    for j in seg:   # A1b: bez wyjątków (poprzednio piesze < 800 m zostawały): SubtourModeChoice wymaga jednego trybu łańcuchowego w objeździe
                        modes[j] = tm
                start = q + 1
            acts = [(a[0], a[1], a[2], (deps[q] if q < len(modes) else np.nan), (modes[q] if q < len(modes) else None)) for q, a in enumerate(acts)]
        for q, a in enumerate(acts):
            rows.append((r.person, q, TYPE[a[0]], a[0], a[1], a[2], a[3], a[4]))
        prow.append(r.person)
    acts = pd.DataFrame(rows, columns=["person", "seq", "type", "cat", "x", "y", "end_s", "mode_next"])
    persons["school"] = [school_of.get(i, (None, None, None))[2] for i in range(len(persons))]
    persons["school_x"] = [school_of.get(i, (np.nan,) * 3)[0] for i in range(len(persons))]
    persons["school_y"] = [school_of.get(i, (np.nan,) * 3)[1] for i in range(len(persons))]
    persons.attrs["p_out"], persons.attrs["wykluczeni_wyjezdzajacy"] = float(p_out), int(len(drop))
    persons.attrs["raking"] = F["report"]; persons.attrs["uczniowie"] = school_info
    return persons, acts, sch
