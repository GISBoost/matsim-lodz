"""A1: pełne plany dnia mieszkańców Łodzi (opcja day_plans = "on" w config/lodz.toml; "off" = dotychczasowe plany bajt w bajt).

Wzorce dnia: dzienniczki EMP 2019 (data/raw/dzienniczki/emp-2019.zip; dni robocze poza wakacjami szkolnymi; miasta 200 tys.-2 mln, TUU2017_RES = 7;
tylko podróże lokalne, mobloc = 1; dni zamknięte w domu), przeważone jednym rakingiem (wykładnicza korekta wag, dual L-BFGS z lekką regularyzacją)
do GUS Mobilność 2024, łódzkie: tabl. 4 (liczba podróży na osobę), tabl. 8 i 9 (cele początkowe i końcowe), tabl. 10 (pary celów), tabl. 11 (czas trwania)
oraz do struktury ludności Łodzi (wiek × praca × płeć, population_lodz.csv). Losowanie wzorca: systematyczne PPS w warstwie wiek × praca × płeć.
Cele: praca/służbowe = budynki pracy OSM (jak plans.py), zakupy = sklepy OSM (errands.osm_pool), usługi, zdrowie, rekreacja, odwiedziny, podwożenie = BDOT10k
(funkcje jak errands.py), szkoła = pojemność wg SIO (pipeline/szkoly.py), odległość = czas EMP × prędkość trybu (log-normalne jądro wokół odległości docelowej).
Uruchom samodzielnie (uv run python -W ignore pipeline/day_plans.py): wypisuje dopasowanie raking (reports/A1_plany_dnia/raking.json).
"""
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
    for i, (b, e, s) in enumerate(zip(ind.band, ind.emp, ind.sex)):
        S[i, sk[(int(b), bool(e), s)]] = 1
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


def fit(P, pop, verbose=False):
    """Raking wag EMP do GUS i struktury ludności Łodzi. pop = ludność uwzględniona (6+, bez wyjeżdżających). Zwraca dict(ind, t, w, report)."""
    ind, t, stats = emp_pool(P)
    pop = pop.assign(band=band_of(pop.age.to_numpy()), emp=pop.employed & (pop.age >= 18))
    pop.loc[pop.band == 0, "emp"] = False
    sh = pop.groupby(["band", "emp", "sex"]).size() / len(pop)
    keys = sorted(set(sh.index) | set(zip(ind.band.astype(int), ind.emp.astype(bool), ind.sex)), key=str)
    keys = [(int(b), bool(e), s) for b, e, s in keys]
    S, K, D, O, Pp, T = features(ind, t, keys)
    g = gus_targets()
    tgt_S = np.array([sh.get(k, 0.0) for k in keys])
    ok = tgt_S > 0   # warstwa bez ludności w Łodzi nie ma ograniczenia; warstwa bez osób w EMP: patrz fallback w draw()
    have = S.sum(0) > 0
    use = ok & have
    cons = [("warstwa " + str(k), S[:, i], tgt_S[i]) for i, k in enumerate(keys) if use[i]]
    cons += [(f"k={j}{'+' if j == 6 else ''}", K[:, j], g["k"][j]) for j in range(7)]
    cons += [("cel " + c, D[:, i], g["dest"][c]) for i, c in enumerate(CATS)]
    cons += [("pocz. " + c, O[:, i], g["orig"][c]) for i, c in enumerate(CATS) if c != "home"]
    cons += [(f"para {a}-{b}", Pp[:, j], g["pair"][j]) for j, (a, b) in enumerate(PAIRS) if (a, b) != ("home", "shop") or True]
    cons += [(f"czas kl.{j}", T[:, j], g["time"][j]) for j in range(12)]
    A = np.column_stack([c[1] for c in cons]); b = np.array([c[2] for c in cons])
    w, res = tilt(A, b, ind.pond_indC.to_numpy(), P.get("rake_ridge", 1e-3))
    got = w @ A
    rep = dict(emp=stats | dict(osoby=len(ind), podroze=len(t)), ograniczenia=[dict(nazwa=n, cel=float(x), emp_bez_wag=float(np.average(c, weights=ind.pond_indC)), po_wagach=float(y))
                                                                         for (n, c, _), x, y in zip(cons, b, got)],
               efektywna_liczba_osob=float(1 / (w ** 2).sum()), zbieznosc=bool(res.success), max_wzgledny_blad=float(np.abs(got / b - 1).max()))
    return dict(ind=ind, t=t, w=w, report=rep, keys=keys)


if __name__ == "__main__":
    import tomllib
    P = tomllib.loads(Path("config/lodz.toml").read_text(encoding="utf-8"))["plans"]
    pop = pd.read_csv("scenarios/lodz/demand/population_lodz.csv")
    pop = pop[pop.age >= 6]
    r = fit(P, pop)["report"]
    Path("reports/A1_plany_dnia").mkdir(exist_ok=True)
    Path("reports/A1_plany_dnia/raking.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in r.items() if k != "ograniczenia"}, ensure_ascii=False))
    for c in r["ograniczenia"]:
        print(f"{c['nazwa']:<26} cel {c['cel']:.4f}  EMP {c['emp_bez_wag']:.4f}  po wagach {c['po_wagach']:.4f}")


# --- cele i plany -----------------------------------------------------------------------------------------------------------------------
TYPE = dict(home="home", work="work", business="work", school="education", shop="shop", service="service", visit="visit", leisure="leisure", escort="escort",
            health="health")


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
        m = self.members[c]
        j = m[rng.choice(len(m), p=self.w[m] / self.w[m].sum())]
        return self.x[j], self.y[j]


def _pools(P, work_b, gmina):
    import geopandas as gpd
    import pyogrio
    import errands
    bd = pyogrio.read_dataframe(P["home_bdot"], encoding="utf-8", columns=["KATEGORIAISTNIENIA", "PRZEWAZAJACAFUNKCJABUDYNKU"])
    bd = bd[bd.KATEGORIAISTNIENIA == "eksploatowany"].copy()
    bd["pt"] = bd.geometry.representative_point()
    bd = bd[bd.pt.within(gmina)].copy()
    bd["area_m2"] = bd.geometry.area
    xy = lambda df: (np.array([q.x for q in df.pt]), np.array([q.y for q in df.pt]), df.area_m2.to_numpy())
    by = lambda funcs: bd[bd.PRZEWAZAJACAFUNKCJABUDYNKU.isin(funcs)]
    pools = dict(work=Pool(*xy(work_b)), business=Pool(*xy(work_b)),
                 shop_c=Pool(*xy(errands.osm_pool("c", bd, P))), shop_s=Pool(*xy(errands.osm_pool("s", bd, P))),
                 service=Pool(*xy(by(errands.TYPES["u"][2]))), health=Pool(*xy(by(errands.OTHER["h"][2]))),
                 visit=Pool(*xy(by(errands.OTHER["v"][2]))), leisure=Pool(*xy(by(errands.OTHER["l"][2]))),
                 escort=Pool(*xy(by(errands.OTHER["p"][2]))))
    return pools, bd, by(["szkoła wyższa"])


def _schools(P, bd_uni):
    """Szkoły i uczelnie z wagami (liczba uczniów); grupy SP, PP, UNI (policealne i branżowe II stopnia z SIO + uczelnie BDOT ze studentami = day_students_total)."""
    s = pd.read_csv(P["day_schools"])
    s = s[s.tier != "brak"].copy()
    s["g"] = s.grupa.replace({"DOR": "UNI"})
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


def draw(P, home_point, work_b, gmina, report=None):
    """Plany dnia: zwraca (persons, acts). home_point(obwod, rng) -> (x, y, hid) z plans.py; work_b = budynki pracy OSM w Łodzi (pt, area_m2)."""
    rng = np.random.default_rng(P["day_seed"])
    pop = pd.read_csv("scenarios/lodz/demand/population_lodz.csv")
    pop = pop[pop.age >= 6].reset_index(drop=True)
    ob = pd.read_csv("scenarios/lodz/demand/workers_by_obwod.csv")
    outb = pd.read_csv("scenarios/lodz/demand/outbound_by_gmina.csv")
    p_out = outb.n.sum() / (ob[f"work_in_city_{P['variant']}"].sum() + outb.n.sum())   # udział pracujących mieszkańców z pracą poza Łodzią (agenci kind=outbound)
    emp = np.flatnonzero(pop.employed.to_numpy())
    drop = emp[rng.random(len(emp)) < p_out]
    pop = pop.drop(index=drop).reset_index(drop=True)
    F = fit(P, pop)
    ind, t, w, keys = F["ind"], F["t"], F["w"], F["keys"]
    pop["band"] = band_of(pop.age.to_numpy())
    pop["emp"] = pop.employed & (pop.age >= 18)
    pop["key"] = list(zip(pop.band.astype(int), pop.emp.astype(bool), pop.sex))
    # próbka: największe reszty w warstwach
    cnt = pop.groupby("key").size()
    ex = cnt * P["sample"]
    n_s = np.floor(ex).astype(int)
    rest = (ex - n_s).sort_values(ascending=False, kind="stable")
    n_s[rest.index[:round(ex.sum()) - n_s.sum()]] += 1
    chosen = []
    for k, n in n_s.items():
        idx = pop.index[pop.key == k].to_numpy()
        chosen.append(rng.choice(idx, size=n, replace=False))
    persons = pop.loc[np.sort(np.concatenate(chosen))].reset_index(drop=True)
    # wzorce: systematyczne PPS w warstwie (wiek, praca, płeć), fallback: bez płci, potem bez pracy
    key_arr = np.array([(int(b), bool(e), s) for b, e, s in zip(ind.band, ind.emp, ind.sex)], dtype=object)
    emp_key = list(zip(ind.band.astype(int), ind.emp.astype(bool), ind.sex))
    pat = np.zeros(len(persons), int)
    for k, g in persons.groupby("key"):
        cand = [i for i, kk in enumerate(emp_key) if kk == k]
        if len(cand) < 1:   # warstwa bez żadnej osoby EMP: fallback bez płci, potem bez pracy (inaczej raking zachowuje skład warstw)
            cand = [i for i, kk in enumerate(emp_key) if kk[:2] == k[:2]]
        if len(cand) < 1:   # warstwa bez żadnej osoby EMP: fallback bez płci, potem bez pracy (inaczej raking zachowuje skład warstw)
            cand = [i for i, kk in enumerate(emp_key) if kk[0] == k[0]]
        cand = np.array(cand)
        c = np.cumsum(w[cand])
        u = (rng.random() + np.arange(len(g))) / len(g) * c[-1]
        pick = cand[np.minimum(np.searchsorted(c, u), len(cand) - 1)]
        pat[g.index.to_numpy()] = rng.permutation(pick)
    persons["emp_pid"] = ind.pid.to_numpy()[pat]
    trips = {pid: g for pid, g in t.groupby("IDENT_IND")}
    # domy
    hp = [home_point(int(o), rng) for o in persons.obwod]
    persons["hx"], persons["hy"], persons["hid"] = [a[0] for a in hp], [a[1] for a in hp], [a[2] for a in hp]
    # szkoły: przydział z pojemnością (waga = liczba uczniów), jądro wokół odległości z czasu EMP
    pools, bd, bd_uni = _pools(P, work_b, gmina)
    sch = _schools(P, bd_uni)
    grp = lambda a: "SP" if a <= 15 else ("PP" if a <= 19 else "UNI")
    school_of = {}
    for g in ("SP", "PP", "UNI"):
        who = [i for i in range(len(persons)) if grp(persons.age[i]) == g and trips.get(persons.emp_pid[i]) is not None
               and (trips[persons.emp_pid[i]].d == "school").any()]
        S = sch[sch.g == g].reset_index(drop=True)
        cap = S.w.to_numpy() * len(who) / S.w.sum()
        rem = cap.copy()
        for i in rng.permutation(who):
            tr = trips[persons.emp_pid[i]]
            first = tr[tr.d == "school"].iloc[0]
            dt = first.DUREE * 60 * SPEED[first["mode"]]
            d = np.hypot(S.x.to_numpy() - persons.hx[i], S.y.to_numpy() - persons.hy[i]) + 100
            p = (np.maximum(rem, 0) + 0.1 * cap) * np.exp(-0.5 * (np.log(d / max(dt, 150.0)) / 0.5) ** 2)
            j = rng.choice(len(S), p=p / p.sum())
            rem[j] -= 1
            school_of[i] = (S.x[j], S.y[j], f"{g}{j}")
    # plany
    rows, prow = [], []
    for i, r in persons.iterrows():
        can_drive = r.age >= 18 and bool(r.license) and r.carAvail != "never"
        home = (r.hx, r.hy)
        acts = [("home", home[0], home[1], np.nan, None)]  # (kategoria, x, y, odjazd [s], tryb następnej nogi)
        tr = trips.get(r.emp_pid)
        work_xy = None
        if tr is not None:
            shift = rng.uniform(-600, 600)
            cur, prev_dep, prev_T = home, 0.0, 0.0
            modes, dists, deps = [], [], []
            for tp in tr.itertuples():
                if tp.d == "home":
                    xy = home
                elif tp.d == "school":
                    xy = school_of[i][:2]
                else:
                    dt = tp.DUREE * 60 * SPEED[tp.mode]
                    if tp.d == "work":
                        if work_xy is None:
                            work_xy = pools["work"].pick(*cur, dt, rng)
                        xy = work_xy
                    elif tp.d == "shop":
                        xy = pools["shop_c" if rng.random() < P["day_shop_c_share"] else "shop_s"].pick(*cur, dt, rng)
                    else:
                        xy = pools[tp.d].pick(*cur, dt, rng)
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
                    for j in seg:
                        if modes[j] != tm and not (modes[j] == "walk" and dists[j] < 800):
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
    persons.attrs["raking"] = F["report"]
    return persons, acts, sch
