"""Atlas Miasta Łodzi, plansza LXIV (P-64), mapa 2: natężenie ruchu 7:30-8:30 w dzień powszedni, 2009 r. PDF wektorowy -> punkty w EPSG:2180.
Georeferencja: przecięcia siatki co 1' (21 południków x 12 równoleżników) -> afiniczna. Liczba = sklejone cyfry etykiety, odcinek = najbliższa czerwona linia;
kontrola odczytu: klasa z grubości linii (legenda) musi zawierać liczbę.
  uv run --with pymupdf python -W ignore pipeline/atlas_p64.py   -> scenarios/lodz/validation/atlas2009_szczyt.csv"""
import re
import numpy as np, pandas as pd, pymupdf
from pyproj import Transformer
p = pymupdf.open("data/raw/atlas/atlas_lodzi_P-64_siec_drogowo_uliczna.pdf")[0]
D = [g for g in p.get_drawings() if g["type"] == "s" and g["rect"].x0 > 960]
near = lambda c, r: c is not None and max(abs(a - b) for a, b in zip(c, r)) < .02
def ends(g):
    it = g["items"]; return np.array([*it[0][1]]), np.array([*it[-1][-1]])
grid = [ends(g) for g in D if near(g["color"], (.43,) * 3) and (g["width"] or 0) < .5]
ver = sorted([l for l in grid if abs(l[0][0] - l[1][0]) < abs(l[0][1] - l[1][1])], key=lambda l: l[0][0] + l[1][0])
hor = sorted([l for l in grid if abs(l[0][0] - l[1][0]) >= abs(l[0][1] - l[1][1])], key=lambda l: l[0][1] + l[1][1])
print("siatka:", len(ver), len(hor)); assert len(ver) == 21 and len(hor) == 12
def cross(a, b):
    A = np.array([a[1] - a[0], b[0] - b[1]]).T; t = np.linalg.solve(A, b[0] - a[0]); return a[0] + t[0] * (a[1] - a[0])
tr = Transformer.from_crs(4326, 2180, always_xy=True); P, Q = [], []
for i, v in enumerate(ver):
    for j, h in enumerate(hor):
        P.append([*cross(v, h), 1]); Q.append(tr.transform(19 + (19 + i) / 60, 51 + (52 - j) / 60))
P, Q = np.array(P), np.array(Q); T = np.linalg.lstsq(P, Q, rcond=None)[0]; err = np.hypot(*(P @ T - Q).T)
print("georeferencja [m]: średnio", err.mean().round(1), "maks.", err.max().round(1)); geo = lambda q: np.c_[q, np.ones(len(q))] @ T
W = {1.2: (24, 200), 1.92: (201, 400), 2.64: (401, 600), 3.6: (601, 1000), 4.32: (1001, 1500), 5.28: (1501, 2500), 6.0: (2501, 4000)}
seg = []
for g in D:
    if near(g["color"], (.66, 0, 0)):
        pts = np.array([[*q] for it in g["items"] for q in it[1:] if hasattr(q, "x")]); 
        if pts[:, 1].max() < 1020: seg.append((min(W, key=lambda w: abs(w - g["width"])), pts))  # bez legendy
ch = []
for b in p.get_text("rawdict")["blocks"]:
    for l in b.get("lines", []):
        for s in l["spans"]:
            for c in s["chars"]:
                if c["c"].isdigit() and abs(s["size"] - 7) < .2 and c["origin"][0] > 970:
                    ch.append((c["c"], np.array(c["origin"]), np.array(l["dir"])))
used, lab = set(), []
for i in range(len(ch)):  # etykieta = cyfry na wspólnej linii bazowej w odstępie jednej szerokości cyfry
    if i in used: continue
    G, go = [i], True; used.add(i)
    while go:
        go = False
        for j in range(len(ch)):
            if j in used or ch[j][2] @ ch[i][2] < .97: continue
            for k in G:
                v = ch[j][1] - ch[k][1]; al, ac = v @ ch[i][2], abs(v @ np.array([-ch[i][2][1], ch[i][2][0]]))
                if ac < .8 and 2.4 < abs(al) < 4.6: G.append(j); used.add(j); go = True; break
    G.sort(key=lambda k: ch[k][1] @ ch[i][2]); u = ch[i][2]
    lab.append((int("".join(ch[k][0] for k in G)), np.mean([ch[k][1] for k in G], 0) + u * 2 + np.array([u[1], -u[0]]) * 2.5, u))
print("odcinki:", len(seg), "etykiety:", len(lab))
def dist(q, pts):
    best = (1e9, None)
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a; t = np.clip((q - a) @ d / max(d @ d, 1e-9), 0, 1); e = np.hypot(*(a + t * d - q))
        if e < best[0]: best = (e, d)
    return best
rows = []
for v, q, u in lab:
    c = sorted(((*dist(q, s), w, s) for w, s in seg), key=lambda z: z[0]); ok = [z for z in c if z[0] < 9 and W[z[2]][0] <= v <= W[z[2]][1]]
    z = ok[0] if ok else c[0]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(z[3], axis=0).T))]; mid = np.array([np.interp(L[-1] / 2, L, z[3][:, k]) for k in (0, 1)])
    a, b = geo(np.array([z[3][0], z[3][-1]])); m = geo(mid[None])[0]
    rows.append(dict(pojazdy_h=v, klasa_ok=bool(ok), odl_pt=round(z[0], 1), klasa=f"{W[z[2]][0]}-{W[z[2]][1]}", x=round(m[0], 1), y=round(m[1], 1), x1=round(a[0], 1), y1=round(a[1], 1), x2=round(b[0], 1), y2=round(b[1], 1)))
t = pd.DataFrame(rows).sort_values("pojazdy_h", ascending=False); t.to_csv("scenarios/lodz/validation/atlas2009_szczyt.csv", index=False, lineterminator="\n")
print("zgodne z klasą linii:", int(t.klasa_ok.sum()), "z", len(t)); print(t[~t.klasa_ok].to_string())
