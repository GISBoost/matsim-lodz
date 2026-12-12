"""L8 (lanes): official road class from BDOT10k (OT_SKJZ_L.KLASADROGI) assigned to network links.
Points every 20 m along the true OSM geometry; nearest BDOT carriageway within 15 m and 30 deg; carriageway with the same street name wins over others.
Link class = class with most points; pewnosc = its share. Check: share of links whose street name agrees, computed without the name preference.
Usage: uv run python -W ignore reports/L8_kalibracja/pasy/bdot_klasy.py -> bdot_klasy.csv"""
import math, re
from collections import Counter
import numpy as np, pandas as pd, pyogrio
from shapely import STRtree
import osmgeom

D = "reports/L8_kalibracja/pasy/"; R, ANG, STEP = 15.0, 30, 20
K = {"autostrada": "A", "droga ekspresowa": "S", "droga główna ruchu przyśpieszonego": "GP", "droga główna": "G", "droga zbiorcza": "Z", "droga lokalna": "L", "droga dojazdowa": "D", "droga wewnętrzna": "W"}
B = pd.concat([pyogrio.read_dataframe(f"/vsizip/data/raw/bdot10k/{p}_GPKG.zip/PL.PZGiK.340.BDOT10k.{p}__OT_SKJZ_L.gpkg",
    columns=["KLASADROGI", "KATEGORIAZARZADZANIA", "KATEGORIAISTNIENIA", "SZEROKOSCNAWIERZCHNI", "ULICANAZWA1", "NUMERDROGI"]) for p in (1061, 1006, 1008, 1020, 1021)], ignore_index=True)
B = B[B.KATEGORIAISTNIENIA == "eksploatowany"].explode(index_parts=False, ignore_index=True); B["k"] = B.KLASADROGI.map(K); assert B.k.notna().all()
L = osmgeom.load(); geo = B.geometry.to_numpy(); tree = STRtree(geo)


def words(s): return {w for w in re.findall(r"\w{4,}", str(s).lower()) if w not in ("aleja", "aleje", "ulica", "rondo", "plac", "generała", "marszałka", "nan")}


def bearing(g, t):
    a, b = g.interpolate(max(t - 5, 0)), g.interpolate(min(t + 5, g.length)); return math.degrees(math.atan2(b.x - a.x, b.y - a.y))


bw = [words(s) for s in B.ULICANAZWA1]; bk, bsz, bkat = B.k.to_numpy(), B.SZEROKOSCNAWIERZCHNI.to_numpy(float), B.KATEGORIAZARZADZANIA.to_numpy()
rows = []
for r in L.itertuples():
    g = r.g; n = max(1, round(g.length / STEP)); lw = words(r.name); hit, plain, w = [], [], []
    for j in range(n):
        t = g.length * (j + .5) / n; p = g.interpolate(t); br = bearing(g, t); c = []
        for i in tree.query(p, predicate="dwithin", distance=R):
            d = abs(bearing(geo[i], geo[i].project(p)) - br) % 180
            if min(d, 180 - d) <= ANG: c.append((geo[i].distance(p), i))
        if not c: continue
        a = min(c)[1]; s = [q for q in c if lw & bw[q[1]]]; b = min(s)[1] if s else a
        hit.append(b); plain.append(a)
    k, m = Counter(bk[i] for i in hit).most_common(1)[0] if hit else ("", 0)
    sel = [i for i in hit if bk[i] == k]
    rows.append((r.link, k, round(m / n, 2), Counter(bkat[i] for i in sel).most_common(1)[0][0] if sel else "", np.median([bsz[i] for i in sel]) if sel else np.nan,
                 (sum(bool(lw & bw[i]) for i in plain) / len(plain)) if lw and plain and any(bw[i] for i in plain) else np.nan))
X = pd.DataFrame(rows, columns="link bdot pewnosc kategoria szer nazwa_ok".split()).merge(L[["link", "name", "ref", "typ", "kl", "grp", "dl", "pasy", "oneway", "x0", "y0"]], on="link")
X.round(2).to_csv(D + "bdot_klasy.csv", index=False, lineterminator="\n")
