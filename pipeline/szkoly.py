"""A1: szkoły Łodzi z wykazu SIO (30.09.2025, powiat 1061) z położeniem z adresów OSM.

Uruchom: uv run python -W ignore pipeline/szkoly.py
Wejścia: data/raw/szkoly/wykaz_szkol_sio_2025-09-30.xlsx (CC BY 4.0), data/raw/osm/lodzkie-261015.osm.pbf (adresy addr:*).
Wyjścia: scenarios/lodz/demand/szkoly_lodz.csv (szkoła, typ, grupa, uczniowie, x, y, tier), scenarios/lodz/demand/szkoly_lodz.json (raport),
         scenarios/lodz/osm/adresy.csv.gz (cache adresów OSM, nie trafia do repo).
Położenie (EPSG:2180), kolejne poziomy: T1 = ten sam adres w OSM (ulica + numer; T1f: ulica dopasowana po ostatnim członie nazwy, gdy pasuje dokładnie jedna), T2 = ta sama ulica, najbliższy numer, T3 = środek ulicy
(średnia punktów adresowych ulicy), brak = nie umiejscowiona (raport podaje liczbę). Bez geokodera zewnętrznego.
Grupy: SP (szkoła podstawowa, uczniowie bez oddziałów przedszkolnych), PP (ponadpodstawowe: LO, technikum, branżowa I stopnia, szkoły artystyczne
ogólnokształcące i licea plastyczne), DOR (policealne, branżowa II stopnia: osoby 19+, traktowane jak uczelnie), ADU (szkoły dla dorosłych wg kategorii uczniów SIO; przydział dorosłym jak DOR).
"""
import json
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

SIO = "data/raw/szkoly/wykaz_szkol_sio_2025-09-30.xlsx"
PBF = "data/raw/osm/lodzkie-261015.osm.pbf"
CACHE = Path("scenarios/lodz/osm/adresy.csv.gz")
OUT = Path("scenarios/lodz/demand/szkoly_lodz.csv")
GROUP = {"Szkoła podstawowa": "SP", "Liceum ogólnokształcące": "PP", "Technikum": "PP", "Branżowa szkoła I stopnia": "PP",
         "Liceum sztuk plastycznych": "PP", "Ogólnokształcąca szkoła baletowa": "PP", "Ogólnokształcąca szkoła muzyczna II stopnia": "PP",
         "Ogólnokształcąca szkoła muzyczna I stopnia": "SP", "Szkoła policealna": "DOR", "Branżowa szkoła II stopnia": "DOR"}
STOP = {"ul", "ulica", "al", "aleja", "aleje", "pl", "plac", "os", "osiedle", "im", "ks", "gen", "marsz", "prof", "dr", "bp", "bpa", "św", "sw", "plk", "inz", "pilota", "kpt", "bl", "skwer", "mgr", "por", "ppor", "mjr", "swietego", "blogoslawionego", "al"}


def norm_street(s):
    s = unicodedata.normalize("NFKD", str(s).lower()).encode("ascii", "ignore").decode()
    s = s.replace("roku", "r").replace("imienia", "im")
    return " ".join(t for t in re.findall(r"[a-z0-9]+", s) if t not in STOP)


def norm_no(s):
    return re.sub(r"[^0-9a-z/]", "", str(s).lower().split(" ")[0]) if pd.notna(s) else ""


def osm_addresses():
    if CACHE.exists():
        return pd.read_csv(CACHE, dtype=str, keep_default_na=False).astype({"x": float, "y": float})
    import osmium
    import geopandas as gpd
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 2180, always_xy=True)
    area = gpd.read_file("scenarios/lodz/area/network_area.geojson").to_crs(4326)
    w, s, e, n = area.total_bounds
    rows = []
    fp = osmium.FileProcessor(PBF).with_locations().with_filter(osmium.filter.KeyFilter("addr:housenumber"))
    for o in fp:
        t = o.tags
        street = t.get("addr:street") or t.get("addr:place")
        if not street:
            continue
        if o.is_node():
            lon, lat = o.location.lon, o.location.lat
        elif o.type_str() == "w":
            try:
                pts = [(nd.lon, nd.lat) for nd in o.nodes]
            except Exception:
                continue
            lon, lat = np.mean([p[0] for p in pts]), np.mean([p[1] for p in pts])
        else:
            continue
        if not (w <= lon <= e and s <= lat <= n):
            continue
        x, y = tr.transform(lon, lat)
        rows.append((street, t["addr:housenumber"], round(x, 1), round(y, 1)))
    a = pd.DataFrame(rows, columns=["street", "no", "x", "y"])
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    a.to_csv(CACHE, index=False)
    return a


def in_city(x, y, city=None):
    import geopandas as gpd
    if city is None:
        city = gpd.read_file("scenarios/lodz/area/gmina.geojson").to_crs(2180).geometry.union_all()
    return gpd.GeoSeries(gpd.points_from_xy(x, y), crs=2180).within(city).to_numpy()


def locate(sio, city=None):
    a = osm_addresses()
    a = a[in_city(a.x, a.y, city)].reset_index(drop=True)   # tylko adresy w Łodzi: bez tego 54 z 305 szkół trafiało na ulicę o tej samej nazwie w innej gminie (ERRORS 25)
    a["s"], a["n"] = a.street.map(norm_street), a.no.map(norm_no)
    a["num"] = a.n.str.extract(r"^(\d+)")[0].astype(float)
    exact = a.drop_duplicates(["s", "n"]).set_index(["s", "n"])[["x", "y"]]
    by_street = {s: g for s, g in a.groupby("s")}
    last = {}
    for k in by_street:
        for t in set(k.split()):
            last.setdefault(t, []).append(k)
    out = []
    for r in sio.itertuples():
        s, n = norm_street(r.ulica if pd.notna(r.ulica) else r.miejsc), norm_no(r.numer)
        if (s, n) in exact.index:
            out.append((*exact.loc[(s, n)], "T1"))
            continue
        g, fuzzy = by_street.get(s), False
        if g is None and s:  # T1/T2 po ostatnim członie nazwy (nazwisko), tylko gdy pasuje dokładnie jedna ulica OSM
            cand = last.get(s.split()[-1], [])
            if len(cand) == 1:
                g, fuzzy = by_street[cand[0]], True
        if g is None:
            out.append((np.nan, np.nan, "brak"))
            continue
        if fuzzy and n in set(g.n):
            c = g[g.n == n].iloc[0]
            out.append((c.x, c.y, "T1f"))
            continue
        num = re.match(r"\d+", n)
        gg = g.dropna(subset=["num"])
        if num and len(gg):
            c = gg.iloc[(gg.num - int(num.group())).abs().argmin()]
            out.append((c.x, c.y, "T2"))
        else:
            out.append((g.x.mean(), g.y.mean(), "T3"))
    return out


if __name__ == "__main__":
    import sys, tomllib
    RING = len(sys.argv) > 1 and sys.argv[1] == "ring"   # D33: szkoły gmin ŁOM poza Łodzią -> szkoly_ring.csv; adresy szukane w gminie szkoły
    if RING:
        OUT = Path("scenarios/lodz/demand/szkoly_ring.csv")
        lom = tuple(p for p in tomllib.loads(Path("config/lodz.toml").read_text(encoding="utf-8"))["area"]["teryt_lom"] if not p.startswith("1061"))
    d = pd.read_excel(SIO)
    d = d[(d.idTerytGmina.astype(str).str.zfill(7).str.startswith(lom) if RING else (d.idTerytPowiat == 1061)) & (d["Czy szkoła"] == 1) & d["Typ podmiotu"].isin(GROUP)].copy()
    d["grupa"] = d["Typ podmiotu"].map(GROUP)
    d.loc[d["Kategoria uczniów"] == "Dorośli", "grupa"] = "ADU"   # LO i SP dla dorosłych: uczniowie to dorośli (A1b), nie młodzież SP/PP
    d["uczniowie"] = (d.ucz_ogolem.fillna(0) - d["w tym_w oddz_przedszk"].fillna(0)).clip(lower=0)
    d = d[d.uczniowie > 0].reset_index(drop=True)
    d = d.rename(columns={"Ulica": "ulica", "Numer domu": "numer", "Miejscowość": "miejsc"})
    if RING:
        gm = pd.read_pickle("output/cache/gminy_dissolved.pkl")  # z plans.py (BREC, gminy miejsko-wiejskie jako części 4/5)
        g6 = d.idTerytGmina.astype(str).str.zfill(7).str[:6]
        loc = [None] * len(d)
        for code, idx in d.groupby(g6).groups.items():
            geom = gm[gm.index.str[:6] == code].union_all()
            for i, v in zip(d.index.get_indexer(idx), locate(d.loc[idx], geom)):
                loc[i] = v
    else:
        loc = locate(d)
    d["x"], d["y"], d["tier"] = zip(*loc)
    k = d.tier != "brak"
    assert RING or in_city(d.x[k], d.y[k]).all(), "szkoła Łodzi poza granicą miasta"
    out = d[["RSPO", "Nazwa placówki", "Typ podmiotu", "grupa", "uczniowie", "ulica", "numer", "x", "y", "tier"]]
    out.columns = ["rspo", "nazwa", "typ", "grupa", "uczniowie", "ulica", "numer", "x", "y", "tier"]
    out.to_csv(OUT, index=False, float_format="%.1f", lineterminator="\n")
    rep = {"szkoly": len(d), "uczniowie": int(d.uczniowie.sum()), "tier": d.tier.value_counts().to_dict(),
           "nieumiejscowione": int((d.tier == "brak").sum()), "uczniowie_nieumiejscowieni": int(d.uczniowie[d.tier == "brak"].sum()),
           "wg_grupy": d.groupby("grupa").agg(n=("RSPO", "size"), uczniowie=("uczniowie", "sum")).to_dict("index"),
           "adresy_osm": len(osm_addresses())}
    OUT.with_suffix(".json").write_text(json.dumps(rep, indent=1, ensure_ascii=False, default=int), encoding="utf-8")
    print(json.dumps(rep, indent=1, ensure_ascii=False, default=int))
