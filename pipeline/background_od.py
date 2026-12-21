"""L6 (metoda Kutna D19/K2-2): macierz O-D ruchu tła (doba, 100%) estymowana z liczników GPR 2025 i SMH 2022 Łodzi (liczniki_linki.csv, D5).
Łódź (D6): strefy = wjazdy/wyjazdy graniczne, gminy ŁOM i heksy w Łodzi (hex_m z config/lodz.toml); trasy z scipy.sparse.csgraph.
Kutno (opis niżej): strefy-gminy powiatu, miasto jedną strefą.

Użycie: uv run python -W ignore pipeline/background_od.py <tau_min> <out_tag> <model_output_dir> [<output_dir> ...]   (seedy runu bez tła, np. R1)
Strefy: wjazdy (początek) i wyjazdy (koniec) na granicy sieci (`scenarios/lodz/demand/border_links.csv`, z plans.py) oraz
gminy powiatu kutnowskiego: K punktów na gminę = budynki losowane wagą powierzchni (jak agenci w plans.py), przypięte do
najbliższego linku poza motorway/trunk (snap_exclude_types). Incydencja ułamkowa: udział z K par punktów (k-ty punkt
początku z k-tym punktem końca), których trasa przechodzi przez licznik. Wersja z jednym węzłem na gminę (do R2) nie
zgadzała się z trasami agentów (reports/etap2/g5_kalibracja/g5_r2.md). Link startowy nie jest liczony (MATSim zaczyna na jego końcu).
Pary wewnątrz gminy dozwolone dla gmin powiatu poza gm. miejską Kutno: bez nich liczniki ruchu lokalnego (Żychlin, Krośniewice)
wypełniały się podróżami przez całe miasto (Krośniewice -> Żychlin przez Objazdową).
Liczniki (cel): GPR SDRDR (DW: SDRR) × udział lekkich × kierunek (jak g5_baseline.py) MINUS natężenie modelu bez tła.
Do dopasowania odcinki poza miastem i Sklęczkowska 91869; 91124 i 91866 zostają do walidacji poza próbą (D19/K4, W2).
Metoda: trasy swobodne (length/freespeed), pary O-D, których trasa przechodzi przez co najmniej jeden licznik dopasowania,
macierz a priori grawitacyjna T0_ij = w_o · w_d · exp(−t_ij / tau), potem mnożnikowa korekta:
T_ij *= exp(Σ_l f_ijl · log(cel_l / przypisane_l) / max(1, Σ_l f_ijl)), przypisane_l = Σ T_ij f_ijl. Średnia ważona (bez kroku ∝ f)
dawała parom z f ≈ 0,05 mnożnik 20× i przeładowanie dróg bez liczników (Objazdowa 506%).
w strefy-gminy = powierzchnia obrysów budynków gminy / średnia. Audyt G5/I4: strefa graniczna = droga i kierunek
(border_zones.py: łańcuch linków granicznych, id = link zewnętrzny), w = natężenie klasy CLS (SDRDR, DW: SDRR) w najbliższym
punkcie GPR tej drogi / średnia stref granicznych. Wcześniej każdy link graniczny był strefą z wagą capacity (`_cap`), więc
DK60 płd. (9 linków w łańcuchu) miała 28% wag wjazdów, a A1 płn. 6%. Pary wjazd -> wyjazd tej samej drogi są pomijane (zawracanie).
ZAŁOŻENIE: postać a priori i tau (brak danych o O-D tła); tau podawane jako wariant (15/30/60 min), nie dobierane pod miasto.
Płaska macierz (tau = inf) dała 2× za dużo na odcinkach miejskich. Pary bez licznika na trasie = 0 (tło tylko tam, gdzie zmierzone).
D20: opcja cls= wybiera klasę pojazdów celu: light (domyślnie, D19: osobowe + mikrobusy + motocykle), lcv (light + dostawcze ≤ 3,5 t),
heavy (ciężarowe > 3,5 t bez i z przyczepami, autobusy, ciągniki; model bez tła = 0, bo dojazdy to osobowe; trasy z prędkością
ograniczoną do 80 km/h, Prawo o ruchu drogowym art. 20 ust. 3 pkt 2). Udział klasy ze struktury rodzajowej GPR (SDR).
Krok 4 poprawek, wariant ODRZUCONY (zone_cnt=1; domyślnie 0): dodatkowy cel na linku każdej strefy granicznej = natężenie klasy odcinka GPR, na którym
leży strefa (border_zones.gpr_nr), × 0,5 na kierunek (ZAŁOŻENIE: ruch przez granicę na tej drodze = ruch tego odcinka), tylko gdy
ten odcinek nie ma licznika w sieci (DK91 płn.-zach., DK91 płd.-zach., DK92 wsch., DW573, DW583). Bez celu strefy ruch tych stref nie miał
ograniczenia (R6 bez celu: DK91 płn.-zach. 4,3× GPR, DK91 płd.-zach. 0,16×). Cel na wszystkich strefach był sprzeczny z licznikiem
91115 na tym samym odcinku DK60 płd. (zjazdy do wsi między strefą a licznikiem) i dał fantomową parę gmin 1002082 -> 1002052 (6 370/dobę).
Wariant zawężony też przekracza progi od_warnings.py (S2 38% km po drogach bez licznika, S4 616, Objazdowa 162%): ruch dopisany do stref
DK91 i DK92 wsch. nie ma licznika na trasie i rozchodzi się drogami lokalnymi (reports/etap2/audyt_g5/poprawki/k4_od.md).
Model bez tła na linku strefy = vol_car R1 (left link: liczy start pracującego na wjeździe, nie liczy końca na wyjeździe; kilkaset poj.).
Audyt D9 (kutno.toml heavy_ends = "work"): dla cls=heavy punkty i waga gminy tylko z budynków pracy (work_any jak plans.py).
E1 (po R4): routes=<output_dir runu z tłem> init=<macierz O-D tego runu>: incydencja z tras wybranych planów w ostatniej
iteracji (agenci t…/h… danej klasy, id = <prefiks><o>_<d>_<k>; udział agentów pary przejeżdżających przez licznik, bez linku
startowego), dla par bez agentów w runie incydencja z tras swobodnych. Start z macierzy init (tylko jej pary), model bez tła
dla lcv = pracujący (r/c/o) z eventów tego runu, czyli w stanie z kongestią.
bound=F (tylko z init): każda para w przedziale [T_init / F, T_init · F]. Bez tego para będąca jedynym nośnikiem licznika
rosła bez ograniczeń (Kutno -> Krośniewice-miasto 1 415 -> 13 257 podróży/dobę, Objazdowa 211%; reports/etap2/g5_kalibracja/g5_r5.md).
Wyjście: scenarios/lodz/demand/background_od_<tag>.csv (o_kind, o, d_kind, d, tt_min, trips_day), <rep>/k2_od_<tag>.{json,png} (rep= katalog, domyślnie reports/L6_tlo).
L8: prior=all (wszystkie pary, skala grup NNLS), cv=K taus=a,b (wybór tau i liczby iteracji z CV na licznikach dopasowania).
"""
import gzip
import io
import json
import re
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import tomllib
import zstandard
from lxml import etree
from shapely import STRtree
from shapely.geometry import LineString, Point

matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.style.use("dark_background")  # ciemny motyw (prośba użytkownika)

TAU, TAG = float(sys.argv[1]), sys.argv[2]
runs = [Path(a) for a in sys.argv[3:] if "=" not in a]
OPT = dict(a.split("=", 1) for a in sys.argv[3:] if "=" in a)  # iters=N (wczesne zatrzymanie), drop=nr,nr (liczniki pominięte)
ITERS = int(OPT.get("iters", 300))
DROP = OPT["drop"].split(",") if OPT.get("drop") else []  # Łódź: nr liczników jako tekst (GPR i SMH „PD…”)
CLS = OPT.get("cls", "light")
CLS_COLS = {"light": ["lekkie_osob"], "lcv": ["lekkie_osob", "lekkie_ciez"],
            "heavy": ["ciez_bez_przycz", "ciez_z_przycz", "autobusy", "ciagniki"]}[CLS]
VMAX = 80 / 3.6 if CLS == "heavy" else np.inf  # D20: prędkość maksymalna ciężarowych
ROUTES = Path(OPT["routes"]) if OPT.get("routes") else None
# D27: dcost=s/m dodaje do kosztu trasy koszt odległości z routera MATSim (berlin7: monetaryDistanceRate 4,165e-4 EUR/m × mUoM 0,10002
# / performing 5,501 /h = 0,02726 s/m). Bez tego trasy estymacji (sam czas) jadą obwodnicami częściej niż agenci w runie (A2 91613: 227 / 120
# z 4000 agentów tła a1e, z kosztem 137), więc tło spada na autostradach o ok. 17%. tt_min (prior grawitacyjny) zostaje czasem jazdy.
DCOST = float(OPT.get("dcost", 0))
TIME = {}
INIT = pd.read_csv(OPT["init"], dtype={"o": str, "d": str}) if OPT.get("init") else None
K = 20  # punkty na gminę
P = tomllib.loads(Path("config/lodz.toml").read_text(encoding="utf-8"))
POWIAT = tuple(P["area"]["teryt_lom"])  # D2: gminy ŁOM
HEX_M = P["counts"]["hex_m"]  # D6: Łódź w heksach (odległość środków)

# --- sieć ---------------------------------------------------------------------------------------------
# Łódź: graf w scipy (csgraph) zamiast networkx: sieć ŁOM ma 31,6 tys. węzłów, a ścieżki odtwarzamy tylko do końców stref
nodes, best, ltype, lnodes = {}, {}, {}, {}  # best[(a, b)] = (t, link): najszybszy link między parą węzłów (jak DiGraph Kutna)
with gzip.open("scenarios/lodz/network.xml.gz", "rb") as f:
    for _, el in etree.iterparse(f, tag=("node", "link")):
        if el.tag == "node":
            nodes[el.get("id")] = (float(el.get("x")), float(el.get("y")))
        else:
            a, b, lid = el.get("from"), el.get("to"), el.get("id")
            t = float(el.get("length")) / min(float(el.get("freespeed")), VMAX)
            TIME[lid] = t
            t += DCOST * float(el.get("length"))
            ltype[lid] = {x.get("name"): x.text for x in el.iter("attribute")}.get("type")
            lnodes[lid] = (a, b)
            if (a, b) not in best or best[(a, b)][0] > t:
                best[(a, b)] = (t, lid)
        el.clear()
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
nid = {n: i for i, n in enumerate(nodes)}
nname = list(nodes)
ekeys = list(best)
GR = csr_matrix(([best[k][0] for k in ekeys], ([nid[k[0]] for k in ekeys], [nid[k[1]] for k in ekeys])), shape=(len(nid), len(nid)))
LINK = {(nid[k[0]], nid[k[1]]): best[k][1] for k in ekeys}


def path_links(pred, s, e):
    """Linki najszybszej ścieżki s -> e (indeksy węzłów) z tablicy poprzedników scipy."""
    out = []
    while e != s:
        p_ = pred[e]
        out.append(LINK[(p_, e)])
        e = p_
    return out[::-1]

# --- strefy: punkty dostępu (węzeł startu, link końcowy) -------------------------------------------------------
rng = np.random.default_rng(int(OPT.get("seed", P["plans"]["seed"])))  # audyt I3: seed=N (referencja z seedami planów)
snap_ids = [l for l in lnodes if ltype[l] not in P["plans"]["snap_exclude_types"]]
tree = STRtree([LineString([nodes[lnodes[l][0]], nodes[lnodes[l][1]]]) for l in snap_ids])
bl = pd.read_csv("scenarios/lodz/demand/border_links.csv").set_index("link")
bz = pd.read_csv("scenarios/lodz/demand/border_zones.csv", dtype={"gpr_nr": str}).drop_duplicates("zone")  # I4: strefa = droga i kierunek
gp = pd.read_csv("scenarios/lodz/validation/gpr_punkty.csv", dtype={"nr": str}).drop_duplicates("nr").set_index("nr")
gp_cls = gp[[c + "_dr" for c in ("motocykle", "osobowe", "mikrobusy", "lekkie_ciez", "ciez_bez_przycz", "ciez_z_przycz", "autobusy", "ciagniki")]]
CLS_DR = {"light": ["motocykle_dr", "osobowe_dr", "mikrobusy_dr"], "lcv": ["motocykle_dr", "osobowe_dr", "mikrobusy_dr", "lekkie_ciez_dr"],
          "heavy": ["ciez_bez_przycz_dr", "ciez_z_przycz_dr", "autobusy_dr", "ciagniki_dr"]}[CLS]
assert bz.gpr_nr.notna().all(), "strefa graniczna bez punktu GPR w border_zones.csv: wagę trzeba ustalić jako ZAŁOŻENIE"
zones = []  # kind, id, x, y, w, starts [(node)], ends [(node, last_link)], road
for r in bz.itertuples():
    a, b = lnodes[r.zone]
    w = float(gp_cls.loc[r.gpr_nr, CLS_DR].sum())  # I4: natężenie klasy na tej drodze (SDRDR; DW: SDRR, ZAŁOŻENIE K2)
    if r.kind == "entry":   # start na końcu linku wjazdowego
        zones.append(("entry", r.zone, bl.x[r.zone], bl.y[r.zone], w, [b] * K, None, r.road))
    else:                   # koniec: wjazd na link wyjazdowy
        zones.append(("exit", r.zone, bl.x[r.zone], bl.y[r.zone], w, None, [(a, r.zone)] * K, r.road))
GM = Path("scenarios/lodz/area/gminy_powiat.gpkg")  # gminy powiatu z BREC (data/raw jest poza gitem, więc runner GHA czyta tę kopię)
if GM.exists():
    gm = gpd.read_file(GM).set_index("GMINA").geometry
else:
    rej = gpd.read_file("data/raw/brec/rej_pl/SU_BREC_2021_REJ.shp", columns=["GMINA"])
    gm = rej[rej.GMINA.str.startswith(POWIAT)].dissolve(by="GMINA").geometry
gm = gm[~gm.index.str.startswith("1061")]  # D6: Łódź nie jako gmina, tylko w heksach (niżej)
# D6: heksy w Łodzi (środki co HEX_M, część wspólna z granicą miasta); strefa bez co najmniej 50 budynków odpada (lasy, łąki)
city = gpd.read_file("scenarios/lodz/area/gmina.geojson").geometry.iloc[0]
from shapely.geometry import Polygon
x0, y0, x1, y1 = city.bounds
R_ = HEX_M / np.sqrt(3)  # promień heksu (od środka do wierzchołka) przy odległości środków HEX_M
hexes = {}
for j, y in enumerate(np.arange(y0, y1 + HEX_M, HEX_M * np.sqrt(3) / 2)):
    for x in np.arange(x0 + (HEX_M / 2 if j % 2 else 0), x1 + HEX_M, HEX_M):
        h = Polygon([(x + R_ * np.cos(np.radians(30 + 60 * k)), y + R_ * np.sin(np.radians(30 + 60 * k))) for k in range(6)]).intersection(city)
        if h.area > 0:
            hexes[f"H{len(hexes):02d}"] = h
bld = gpd.read_file("scenarios/lodz/osm/features.gpkg", layer="buildings")
bld["pt"], bld["a"] = bld.geometry.representative_point(), bld.geometry.area
if CLS == "heavy" and P["plans"].get("heavy_ends", "all") == "work":  # audyt D9: końce ciężkich w budynkach pracy, jak plans.py work_any
    lu = gpd.read_file("scenarios/lodz/osm/features.gpkg", layer="landuse")
    in_lu = bld.index.isin(gpd.sjoin(bld.set_geometry("pt")[["pt"]], lu[lu.landuse.isin(P["plans"]["work_landuse"])][["geometry"]],
                                     predicate="within").index)
    bld = bld[bld.building.isin(P["plans"]["work_buildings"]) | bld.amenity.notna() | bld.shop.notna() | bld.office.notna()
              | ((bld.building == "yes") & in_lu)]
HEXSET = set()
for code, geom in list(gm.items()) + list(hexes.items()):
    inb = bld[bld.pt.within(geom)]
    if code.startswith("H"):
        if len(inb) < 50:
            continue
        HEXSET.add(code)
    pick = inb.iloc[rng.choice(len(inb), size=K, p=(inb.a / inb.a.sum()).to_numpy())]
    _, li = tree.query_nearest(list(pick.pt), all_matches=False)
    ls = [snap_ids[i] for i in li]
    zones.append(("gmina", code, float(np.average(inb.pt.x, weights=inb.a)), float(np.average(inb.pt.y, weights=inb.a)),
                  inb.a.sum(), [lnodes[l][1] for l in ls], [(lnodes[l][0], l) for l in ls], code))
Z = pd.DataFrame(zones, columns=["kind", "id", "x", "y", "w", "starts", "ends", "road"])
gpd.GeoDataFrame({"zone": sorted(hexes)}, geometry=[hexes[h] for h in sorted(hexes)], crs=2180).to_file(
    "scenarios/lodz/demand/hex_zones.geojson", driver="GeoJSON")  # D6: wszystkie heksy (lekkie i ciężkie mają różne zbiory stref), dla plans.py i od_warnings.py
for b in (Z.kind == "gmina", Z.kind != "gmina"):  # gminy i strefy graniczne: każda grupa ze średnią 1 (jak dotąd)
    Z.loc[b, "w"] = Z.w[b] / Z.w[b].mean()
O, D = Z[Z.kind != "exit"].reset_index(drop=True), Z[Z.kind != "entry"].reset_index(drop=True)

# --- liczniki --------------------------------------------------------------------------------------------
g = pd.read_csv("scenarios/lodz/validation/liczniki_linki.csv", dtype={"link": str, "nr": str})  # D5: GPR + SMH 2022, kolumna fit
g["gpr"] = g[[c + "_dr" for c in CLS_COLS]].sum(axis=1) * g.udzial_kier  # audyt K2: struktura SDRDR (DW: SDRR, ZAŁOŻENIE)
ZONE_CNT = OPT.get("zone_cnt", "0") == "1"  # wariant odrzucony w kroku 4 (sygnały S2/S4), domyślnie wyłączony
if ZONE_CNT:  # krok 4 poprawek: cel na każdej strefie granicznej = odcinek GPR, na którym leży (border_zones.gpr_nr) × 0,5 na kierunek
    zb = Z[Z.kind != "gmina"].merge(bz[["zone", "gpr_nr"]], left_on="id", right_on="zone")
    zb = zb[~zb.gpr_nr.astype(int).isin(g.nr)]  # tylko odcinki bez licznika w sieci (inaczej cel strefy i licznika są sprzeczne, DK60 płd.)
    g = pd.concat([g, pd.DataFrame({"nr": 900001 + np.arange(len(zb)), "droga": [f"strefa {k} {r}" for k, r in zip(zb.kind, zb.road)],
                                    "link": zb.id, "gpr": [float(gp_cls.loc[n, CLS_DR].sum()) * 0.5 for n in zb.gpr_nr]})],
                  ignore_index=True)
g["w"], g["links"] = 1.0, g.link
if "extra" in OPT:  # A1c C4: dodatkowe, słabsze cele (Atlas P-64, 2009): przekrój = suma linków, waga extra_w; odcinki z linkiem licznika GPR/SMH (też walidacji) pominięte
    ex, known = pd.read_csv(OPT["extra"]), set(g.link)
    ex = ex[[not known & set(s.split()) for s in ex.links]]
    g = pd.concat([g, pd.DataFrame({"nr": [f"X{i}" for i in range(len(ex))], "droga": "atlas", "link": ex.links.str.split().str[0].values, "links": ex.links.values,
                                    "gpr": ex.light.values, "fit": True, "w": float(OPT["extra_w"])})], ignore_index=True)
    print("extra targets:", len(ex), "w", OPT["extra_w"])
vol, zvol = [], []
for d in runs:
    c = etree.parse(str(d / "output_config.xml"))
    s = float(c.find(".//module[@name='qsim']/param[@name='flowCapacityFactor']").get("value"))
    l = pd.read_csv(d / "output_links.csv.zst", sep=";", dtype={"link": str}).set_index("link")
    vol.append(g.links.map(lambda q: sum(l.vol_car.get(i, 0) for i in q.split())) / s)
    zvol.append(Z.id.map(lambda i: l.vol_car.get(str(i), 0)) / s)
g["model"] = pd.concat(vol, axis=1).mean(axis=1) if CLS != "heavy" else 0.0
if CLS == "heavy" and OPT.get("bus"):  # przegląd 2026-12-15: autobusy ZDiT z rozkładu (autobusy_linki.py) to znana część ciężkich na liczniku
    _bus = pd.read_csv(OPT["bus"], dtype={"link": str}).set_index("link").buses
    g["model"] = g.links.map(lambda q: sum(float(_bus.get(i, 0)) for i in q.split()))
    print("buses on counted sections:", round(g.model.sum()))
if ROUTES is not None and CLS != "heavy":  # E1: pracujący z eventów runu z tłem (vol_car zawiera tam też tło)
    s = float(etree.parse(str(ROUTES / "output_config.xml")).find(".//module[@name='qsim']/param[@name='flowCapacityFactor']").get("value"))
    want, kc = set(g.link), {}
    pat = re.compile(r'type="entered link" link="([^"]+)" vehicle="([rcod])')
    with zstandard.ZstdDecompressor().stream_reader(open(ROUTES / "output_events.xml.zst", "rb")) as f:
        for line in io.TextIOWrapper(f, encoding="utf-8"):
            m = pat.search(line)
            if m and m[1] in want:
                kc[m[1]] = kc.get(m[1], 0) + 1
    g["model"] = g.link.map(lambda l: kc.get(l, 0) / s)
g["target"] = (g.gpr - g.model).clip(lower=0)
g["fit"] = g.fit.astype(bool) & ~g.nr.isin(DROP)  # D5: 1/3 punktów do walidacji (pomiary_lodz.py)
cnt = {l: i for i, r in g.iterrows() for l in r.links.split()}

# --- trasy i incydencja ułamkowa ------------------------------------------------------------------------
pairs = []  # (oi, di, tt_min, {indeks licznika: udział})
for oi, o in O.iterrows():
    st = sorted(set(o.starts))
    dist_, pred_ = dijkstra(GR, directed=True, indices=[nid[n] for n in st], return_predecessors=True)
    sp = {n: (dist_[i], pred_[i]) for i, n in enumerate(st)}
    for di, d in D.iterrows():
        same = o.kind == "gmina" and d.kind == "gmina" and o.id == d.id
        if (same and str(o.id).startswith("H")) or (not same and np.hypot(o.x - d.x, o.y - d.y) < 1500) \
                or (o.kind == "entry" and o.road == d.road):
            continue  # D6: ruch wewnątrz heksu Łodzi poza tłem (krótki); zawracanie na tej samej granicy (I4: tej samej drodze)
        hits, tts, ok = {}, [], 0
        for k in range(K):
            dist, pred = sp[o.starts[k]]
            en, last = d.ends[(k + same) % K]  # w tej samej gminie: inny budynek końca niż początku
            if not np.isfinite(dist[nid[en]]):
                continue
            ok += 1
            pl_ = path_links(pred, nid[o.starts[k]], nid[en])
            tts.append(sum(TIME[l] for l in pl_) if DCOST else dist[nid[en]])
            for l in ([o.id] if o.kind == "entry" else []) + pl_ + [last]:  # link wjazdu: cel strefy
                if l in cnt:
                    hits[cnt[l]] = hits.get(cnt[l], 0) + 1
        if ok:
            pairs.append((oi, di, float(np.mean(tts)) / 60, {h: c / ok for h, c in hits.items()}))
route_pairs = 0
if ROUTES is not None:  # E1: incydencja z tras runu
    pre = "h" if CLS == "heavy" else "t"
    agents, hits_r = {}, {}
    plans = etree.iterparse(zstandard.ZstdDecompressor().stream_reader(open(ROUTES / "output_plans.xml.zst", "rb")), tag="person")
    for _, el in plans:
        pid = el.get("id")
        if pid.startswith(pre):
            o, d = pid[1:].split("_")[:2]
            pl = [x for x in el.findall("plan") if x.get("selected") == "yes"][0]
            r = pl.find("leg[@mode='car']/route")
            links = (r.text or "").split()[1:]
            agents[(o, d)] = agents.get((o, d), 0) + 1
            hc = hits_r.setdefault((o, d), {})
            for h in {cnt[l] for l in links if l in cnt}:
                hc[h] = hc.get(h, 0) + 1
        el.clear()
    new = []
    for p in pairs:
        key = (str(O.id[p[0]]), str(D.id[p[1]]))
        if key in agents:
            route_pairs += 1
            p = (p[0], p[1], p[2], {h: c / agents[key] for h, c in hits_r[key].items()})
        new.append(p)
    pairs = new
# L8 (prior=all): wszystkie pary wzorca grawitacyjnego, skala osobno dla 4 grup par (NNLS na licznikach dopasowania), potem korekta
# komórek tylko par z licznikiem na trasie. Bez prior=all: tylko pary z licznikiem (Kutno D19), skala z samej korekty.
# Powód (L8): liczniki dopasowania stoją głównie na drogach GPR, więc tło „tylko tam, gdzie zmierzone” trafia na arterie
# (mapa 2018, run L7: primary 1,28×, tertiary 0,67× pomiaru). Mniej niewiadomych niż komórek: Marzano i in. 2009 (docs/research/lit_odme.md).
PRIOR_ALL = OPT.get("prior") == "all"
F = pairs if PRIOR_ALL else [p for p in pairs if any(g.fit[h] for h in p[3])]
MINX = float(OPT.get("minxkm", 0))  # D33: pary wjazd -> wyjazd bliżej niż MINX km w linii prostej pomijane (ZAŁOŻENIE: granica tnie miasto, np. Łask 483 <-> 473;482)
if MINX:
    _n0 = len(F)
    F = [p for p in F if not (O.kind[p[0]] == "entry" and D.kind[p[1]] == "exit" and np.hypot(O.x[p[0]] - D.x[p[1]], O.y[p[0]] - D.y[p[1]]) < MINX * 1000)]
    print(f"minxkm={MINX:g}: pominięte pary granica-granica {_n0 - len(F)}")
GRP_NAMES = ["tranzyt", "granica", "gmina_LOM", "lodz_heks_heks"]
GRP = np.array([0 if O.kind[p[0]] == "entry" and D.kind[p[1]] == "exit" else 1 if O.kind[p[0]] == "entry" or D.kind[p[1]] == "exit"
                else 3 if str(O.id[p[0]]).startswith("H") and str(D.id[p[1]]).startswith("H") else 2 for p in F], dtype=int)
TT, WOD = np.array([p[2] for p in F]), np.array([O.w[p[0]] * D.w[p[1]] for p in F])
BOUND = float(OPT.get("bound", "inf"))
BOUND0 = float(OPT.get("bound0", "inf"))  # Łódź (D9): ograniczenie względem a priori; bez init
fit, WT = g.fit.to_numpy(), g.w.to_numpy()
# D28 (marg=border, propozycja do akceptacji przy C5): wjazdy i wyjazdy strefy granicznej trzymają się kordonu GPR. Bez tego prior
# w_o·w_d·exp(−tt/τ) mnoży wagę GPR przez dostępność celów: a1g DW473–483 płd-zach 1,25–1,9× ½ GPR, DK91 i DW703 płn-zach 0,3–0,5×.
# Cel = ½ SDRDR klasy (ZAŁOŻENIE: kierunki po równo, jak Kutno zone_cnt) − natężenie populacji na linku strefy (runy bez tła).
MARG = OPT.get("marg", "")  # "border" (D28) albo "split" (D29)
ZMOD = pd.concat(zvol, axis=1).mean(axis=1).to_numpy() if CLS != "heavy" else np.zeros(len(Z))
_bzn = bz.set_index("zone").gpr_nr
_nz = bz.groupby(["kind", "gpr_nr"]).zone.count()  # strefy na tym samym punkcie GPR (485 i 473;485 płd) dzielą jego natężenie
ZTGT = {(r.kind, r.id): max(float(gp_cls.loc[n, CLS_DR].sum()) / 2 / _nz[(r.kind, n)] - ZMOD[i], 1.0)
        for i, r in Z.iterrows() if r.kind != "gmina" for n in [_bzn[r.id]]}
OIX, DIX = {z: i for i, z in enumerate(O.id[O.kind == "entry"])}, {z: i for i, z in enumerate(D.id[D.kind == "exit"])}
PO = np.array([OIX.get(O.id[p[0]], -1) if O.kind[p[0]] == "entry" else -1 for p in F])
PD = np.array([DIX.get(D.id[p[1]], -1) if D.kind[p[1]] == "exit" else -1 for p in F])
TGT_O = np.array([ZTGT[("entry", z)] for z in OIX]); TGT_D = np.array([ZTGT[("exit", z)] for z in DIX])
real = fit & ~g.nr.str.startswith("X").to_numpy()  # CV tylko na prawdziwych licznikach
gpr_, model_, target_ = g.gpr.to_numpy(), g.model.to_numpy(), g.target.to_numpy()
idx = [np.array(list(p[3].keys()), dtype=int) for p in F]
frac = [np.array(list(p[3].values())) for p in F]
# incydencja licznik x para (udział tras pary przez licznik) jako macierz rzadka: ta sama arytmetyka co pętle po parach, szybciej (CV)
from scipy.sparse import diags
M = csr_matrix((np.concatenate(frac + [np.zeros(0)]), (np.concatenate(idx + [np.zeros(0, dtype=int)]),
                np.repeat(np.arange(len(F)), [len(i) for i in idx]))), shape=(len(g), len(F)))


def assign(T):
    return M @ T


def _ipf(T):  # D28: wjazdy i wyjazdy stref granicznych do celów kordonu (w miejscu)
    for _ in range(30):
        for key, tgt in ((PO, TGT_O), (PD, TGT_D)):
            m = key >= 0
            s_ = np.bincount(key[m], weights=T[m], minlength=len(tgt))
            T[m] *= np.where(s_ > 0, tgt / np.maximum(s_, 1e-9), 1.0)[key[m]]


# D35 (trk=a,b,...): skala tranzytu (wjazd -> wyjazd) w priorze przed IPF do kordonu. Wagi stref granicznych (GPR) i gmin (powierzchnia) mają
# różne jednostki, więc podział kordonu na tranzyt i ruch do wnętrza był umowny. Jeden parametr, wybór z CV na licznikach dopasowania.
TRKS = [float(x) for x in OPT.get("trk", "1").split(",")]
TRK = TRKS[0]
# D35 (trtau=inf albo minuty; domyślnie = tau): osobny zanik dla tranzytu. Czas przejazdu przez obszar sieci nie jest długością podróży
# tranzytowej, więc wspólne krótkie tau kasowało długie przejazdy (A1 płn.-płd.: 1,0 -> 0,7 pomiaru w d35b).
TRTAU = float(OPT["trtau"]) if "trtau" in OPT else None
# D38c (hexmin=a,b,...): smallest Lodz hex-hex background in trips/day (prior=all), chosen by CV like trk. Non-household traffic
# inside the city (vans, taxis, business trips) is not in the GUS survey; NNLS replaced it with the ŁOM group scaled x1000.
HEXMINS = [float(x) for x in OPT.get("hexmin", "0").split(",")]
HEXMIN = HEXMINS[0]


def estimate(tau, fitm, iters, evalm=None):
    """Macierz po `iters` iteracjach korekty na licznikach fitm; evalm: suma kwadratów błędu na tych linkach po każdej iteracji."""
    T = WOD * np.exp(-TT / np.where(GRP == 0, TRTAU or tau, tau)) * np.where(GRP == 0, TRK, 1.0)
    if INIT is not None:  # E1: start z macierzy runu, tylko jej pary
        t0 = {(r.o, r.d): r.trips_day for r in INIT.itertuples()}
        T = np.array([t0.get((str(O.id[p[0]]), str(D.id[p[1]])), 0.0) for p in F])
    alpha = np.ones(len(GRP_NAMES))
    split, off = MARG == "split", np.zeros(len(g))
    if split:  # D29: pary przez kordon (tranzyt, granica) = prior przeskalowany IPF do kordonu GPR; podział tranzyt / cele wewnątrz z priora
        _ipf(T)
        off = assign(np.where(GRP <= 1, T, 0.0))
    if PRIOR_ALL:
        from scipy.optimize import nnls
        A = (M @ csr_matrix((T, (np.arange(len(F)), GRP)), shape=(len(F), len(GRP_NAMES)))).toarray()
        cols = np.flatnonzero(A[fitm].sum(axis=0) > 0)
        if split:
            cols = cols[cols >= 2]  # NNLS skaluje tylko grupy wewnętrzne, cel pomniejszony o ruch przez kordon
        alpha = np.ones(len(GRP_NAMES)) if split else np.zeros(len(GRP_NAMES))
        Aw, bw = A[fitm][:, cols] * np.sqrt(WT[fitm])[:, None], (target_ - off)[fitm] * np.sqrt(WT[fitm])
        if HEXMIN > 0 and 3 in cols:  # D38c: lower bound of the Lodz hex-hex scale (trips/day), NNLS set it to 0 since d35b
            from scipy.optimize import lsq_linear
            lb = np.where(cols == 3, HEXMIN / max(T[GRP == 3].sum(), 1e-9), 0.0)
            alpha[cols] = lsq_linear(Aw, bw, bounds=(lb, np.inf)).x
        else:
            alpha[cols] = nnls(Aw, bw)[0]
        T = T * alpha[GRP]
    if MARG == "border":  # D28: marginesy stref granicznych = ½ GPR klasy − ruch populacji na linku strefy (IPF), gminy bez ograniczenia
        _ipf(T)
    T_init, curve = T.copy(), []
    for it in range(iters + 1):
        assigned = assign(T)
        if evalm is not None:
            curve.append(float(((model_ + assigned - gpr_)[evalm] ** 2).sum()))
        if it == iters:
            break
        ratio = np.clip(np.where(assigned > 0, np.maximum(target_, 1) / np.maximum(assigned, 1e-9), 1), 0.05, 20)
        Mf = (diags(fitm * WT) @ M).T  # tylko liczniki fitm
        T = T * np.exp((Mf @ np.log(ratio)) / np.maximum(1.0, Mf @ np.ones(len(g))))  # krok ∝ udział: para rzadko przez licznik prawie się nie zmienia
        if INIT is not None and np.isfinite(BOUND):
            T = np.clip(T, T_init / BOUND, T_init * BOUND)
        if np.isfinite(BOUND0):  # Łódź L6 (D9): para najwyżej BOUND0 × od wzorca grawitacyjnego przy wspólnej skali (mediana T / T0)
            sc = float(np.median(T / T_init))
            T = np.clip(T, T_init * sc / BOUND0, T_init * sc * BOUND0)
    return T, curve, alpha


# L8 (cv=K): liczba iteracji i tau z walidacji krzyżowej K-krotnej na odcinkach dopasowania (podział po nr odcinka, seed 5);
# punkty walidacji D5 nie biorą udziału w wyborze (lit_odme.md, zalecenie 1: TAG M3.1 wymaga niezależnego zbioru walidacji).
CVK, CV_REP = int(OPT.get("cv", 0)), None
if CVK:
    TAUS = [float(x) for x in OPT.get("taus", str(TAU)).split(",")]
    perm = np.random.default_rng(5).permutation(sorted(g[real].nr.unique()))
    CVB = float(OPT.get("cvblock", 0))  # D33: foldy z bloków przestrzennych (siatka CVB m, numer bloku mod K), liczniki jednej okolicy w jednym foldzie
    if CVB:
        _gx = g[real].drop_duplicates("nr").set_index("nr")
        _gx = _gx.assign(E=_gx.x.fillna(_gx.E), N=_gx.y.fillna(_gx.N))  # GPR: x/y, SMH (PD…): E/N
        _bl = sorted({(int(_gx.E[n] // CVB), int(_gx.N[n] // CVB)) for n in _gx.index})
        _bk = {b: i for i, b in enumerate(np.random.default_rng(5).permutation(len(_bl)))}
        _fold = {n: _bk[_bl.index((int(_gx.E[n] // CVB), int(_gx.N[n] // CVB)))] % CVK for n in _gx.index}
        _sizes = [sum(1 for v in _fold.values() if v == k) for k in range(CVK)]
        perm = {k: {n for n, v in _fold.items() if v == k} for k in range(CVK)}
        print(f"cv bloki {CVB:g} m: {len(_bl)} bloków, liczniki w foldach {_sizes}")
    n_fit, mean_fit = int(real.sum()), float(gpr_[real].mean())
    CV_REP = {}
    for tau, TRK, HEXMIN in [(t, k, h) for t in TAUS for k in TRKS for h in HEXMINS]:
        sse = np.zeros(ITERS + 1)
        for k in range(CVK):
            hold = g.nr.isin(perm[k] if CVB else set(perm[k::CVK])).to_numpy() & fit
            sse += np.array(estimate(tau, fit & ~hold, ITERS, hold)[1])
        key = (f"{tau:g}" if len(TRKS) == 1 else f"{tau:g}/trk{TRK:g}") + (f"/hex{HEXMIN:g}" if len(HEXMINS) > 1 else "")
        CV_REP[key] = np.sqrt(sse / n_fit) / mean_fit * 100  # %RMSE (FHWA) na odłożonych linkach, po iteracjach
        print(f"cv tau={key}: %RMSE it0={CV_REP[key][0]:.1f} min={CV_REP[key].min():.1f} przy it={int(CV_REP[key].argmin())}")
    _best = min(CV_REP, key=lambda k: CV_REP[k].min())
    ITERS = int(CV_REP[_best].argmin())
    TAU, TRK = float(_best.split("/")[0]), float(_best.split("trk")[1].split("/")[0]) if "trk" in _best else TRKS[0]
    HEXMIN = float(_best.split("hex")[1]) if "hex" in _best else HEXMINS[0]
    print(f"cv wybór: tau={TAU:g}, trk={TRK:g}, hexmin={HEXMIN:g}, iters={ITERS}")
T, _, ALPHA = estimate(TAU, fit, ITERS)
assigned = np.zeros(len(g))
for t, i, f in zip(T, idx, frac):
    assigned[i] += t * f
g["background"] = assigned
g["model_plus_bg"] = g.model + g.background

od = pd.DataFrame([dict(o_kind=O.kind[p[0]], o=O.id[p[0]], d_kind=D.kind[p[1]], d=D.id[p[1]], tt_min=round(p[2], 1),
                        trips_day=round(t, 2)) for t, p in zip(T, F)])
od_all = float(od.trips_day.sum())
od = od[od.trips_day >= (0.05 if PRIOR_ALL else 0.5)].sort_values("trips_day", ascending=False)  # L8: przy wszystkich parach próg niższy, bo pary są małe
od.to_csv(f"scenarios/lodz/demand/background_od_{TAG}.csv", index=False, lineterminator="\n")

sec = g.groupby("nr", sort=False).agg(droga=("droga", "first"), fit=("fit", "first"), gpr=("gpr", "sum"), model=("model", "sum"),
                                      background=("background", "sum")).reset_index()
sec["model_plus_bg"] = sec.model + sec.background
sec["ratio_before"], sec["ratio_after"] = sec.model / sec.gpr, sec.model_plus_bg / sec.gpr
geh = lambda m, c: np.sqrt(2 * (m - c) ** 2 / (m + c)) / np.sqrt(24)  # GEH godzinowy ze średniej godziny doby (orientacyjnie)
sec["geh_hourly_mean"] = geh(sec.model_plus_bg, sec.gpr)
kz = lambda k: od[(od.o_kind == k) | (od.d_kind == k)].trips_day.sum()
rep = {"prior": "all" if PRIOR_ALL else "pary_z_licznikiem", "alpha_grup": dict(zip(GRP_NAMES, [round(float(a), 6) for a in ALPHA])),
       "podroze_przed_progiem": round(od_all), "cv_k": CVK,
       "cv_pct_rmse": {str(t): [round(float(c[i]), 2) for i in range(len(c))] for t, c in CV_REP.items()} if CV_REP else None,
       "runs": [str(d) for d in runs], "cls": CLS, "dcost_s_per_m": DCOST, "marg": MARG, "border_targets": {f"{k[0]} {Z.road[Z.id == k[1]].iloc[0]}": round(v) for k, v in ZTGT.items()}, "routes": str(ROUTES), "init": OPT.get("init"), "pairs_with_route_incidence": route_pairs, "bound": OPT.get("bound"), "bound0": OPT.get("bound0"), "tau_min": TAU, "iters": ITERS, "dropped_counts": DROP, "zone_cnt": ZONE_CNT, "zones": Z.kind.value_counts().to_dict(),
       "border_weights": {f"{r.kind} {r.road}": round(float(r.w), 3) for r in Z[Z.kind != "gmina"].itertuples()}, "od_pairs_with_count": len(F),
       "od_pairs_kept": len(od), "trips_day_100pct": round(float(od.trips_day.sum())),
       "trips_by_type": {"tranzyt_wjazd_wyjazd": round(float(od[(od.o_kind == "entry") & (od.d_kind == "exit")].trips_day.sum())),
                         "granica_gmina": round(float(od[(od.o_kind == "entry") & (od.d_kind == "gmina")].trips_day.sum()
                                                      + od[(od.o_kind == "gmina") & (od.d_kind == "exit")].trips_day.sum())),
                         "gmina_gmina": round(float(od[(od.o_kind == "gmina") & (od.d_kind == "gmina")].trips_day.sum())),
                         "w_tym_wewnatrz_gminy": round(float(od[(od.o_kind == "gmina") & (od.o == od.d)].trips_day.sum()))},
       "fit_links_rmse": round(float(np.sqrt(((g.model_plus_bg - g.gpr)[g.fit] ** 2).mean())), 1),
       "sections": sec.round(3).to_dict(orient="records"),
       "top_od": od.head(15).to_dict(orient="records"),
       "top_od_via_validation": {str(nr): sorted([dict(o=O.id[p[0]], d=D.id[p[1]], trips=round(float(t)),
                                                 fit_counts=sorted({str(g.nr[h]) for h in p[3] if g.fit[h]}))
                                            for t, p in zip(T, F) if any(g.nr[h] == nr for h in p[3])],
                                           key=lambda r: -r["trips"])[:8] for nr in sorted(g[~g.fit].nr.unique())[:12]}}
json.dump(rep, open(f"{OPT.get('rep', 'reports/L6_tlo')}/k2_od_{TAG}.json", "w", encoding="utf-8", newline="\n"), indent=1, ensure_ascii=False)

fig, axs = plt.subplots(1, 2, figsize=(15, 6.5), gridspec_kw={"width_ratios": [1.3, 1]})
ax = axs[0]  # Łódź: 124 liczniki, więc scatter zamiast słupków (Kutno: 15)
for f_, mk, lab in ((True, "o", "dopasowanie"), (False, "s", "walidacja")):
    q = sec[sec.fit == f_]
    ax.scatter(q.model, q.gpr, s=14, marker=mk, color="#2e86ab", alpha=0.7, label=f"model bez tła, {lab}")
    ax.scatter(q.model_plus_bg, q.gpr, s=18, marker=mk, color="#f18f01", alpha=0.85, label=f"model + tło, {lab}")
lim = float(max(sec.gpr.max(), sec.model_plus_bg.max())) * 1.05
ax.plot([0, lim], [0, lim], color="0.6", lw=0.8, ls="--"); ax.set_xlim(0, lim); ax.set_ylim(0, lim)
ax.set_xlabel("model [poj./dobę, oba kierunki, 100%]"); ax.set_ylabel(f"pomiar ({CLS}) [poj./dobę]"); ax.legend(fontsize=8, loc="upper left")
ax.set_title(f"L6: dopasowanie tła (GPR + SMH 2022), tau = {TAU:g} min; [walidacja] = poza dopasowaniem (D5)", fontsize=10)
ax = axs[1]
for r in od.head(60).itertuples():
    o, d = O[O.id == r.o].iloc[0], D[D.id == r.d].iloc[0]
    ax.plot([o.x, d.x], [o.y, d.y], color="#f18f01", alpha=0.25, lw=0.3 + r.trips_day / od.trips_day.max() * 6)
ax.scatter(Z[Z.kind == "gmina"].x, Z[Z.kind == "gmina"].y, s=20, color="#3ddc97", zorder=5, label="gminy ŁOM i heksy Łodzi")
ax.scatter(Z[Z.kind != "gmina"].x, Z[Z.kind != "gmina"].y, s=8, color="#d1495b", zorder=5, label="wjazdy / wyjazdy")
ax.set_aspect("equal"); ax.set_axis_off(); ax.legend(fontsize=8)
ax.set_title(f"60 największych relacji tła ({rep['trips_day_100pct']} podróży/dobę w 100%)", fontsize=10)
fig.text(0.01, 0.005, "Jak czytać: lewy = liczniki GPR 2025 i SMH 2022 (oś Y: pomiar klasy pojazdów; oś X: model bez tła = niebieskie, model + tło na trasach swobodnych = "
         "pomarańczowe; kółka = dopasowanie, kwadraty = walidacja D5; przerywana = 1:1); prawy = 60 największych relacji tła (grubość ∝ podróże/dobę). "
         "Źródła: GDDKiA GPR 2025, SMH 2022 Łódź, runy bez tła. Skrypt: pipeline/background_od.py", fontsize=7, wrap=True)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(f"{OPT.get('rep', 'reports/L6_tlo')}/k2_od_{TAG}.png", dpi=120)
print(json.dumps({k: v for k, v in rep.items() if k not in ("sections", "top_od")}, ensure_ascii=False, indent=1))
print(sec[["nr", "droga", "fit", "gpr", "model", "background", "model_plus_bg", "ratio_before", "ratio_after"]].round(2).to_string())
