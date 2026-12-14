"""Atlas P-64 (7:30-8:30, 2009) vs noise map 2018 (SDR) vs model on the same points. Run from the repo root after pipeline/atlas_p64.py:
  uv run python -W ignore reports/atlas_p64/porownanie.py   -> porownanie.png + numbers on stdout"""
import gzip
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
from lxml import etree
from scipy.spatial import cKDTree
a = pd.read_csv("scenarios/lodz/validation/atlas2009_szczyt.csv"); n0 = len(a); a = a[a.klasa_ok].reset_index(drop=True)
m = pd.read_csv("scenarios/lodz/validation/walidacja_2018.csv", keep_default_na=False); m = m[m.links != ""]; m["sdr"] = m.sdr.astype(float)
N, K = {}, {}
for _, e in etree.iterparse(gzip.open("scenarios/lodz/network.xml.gz"), tag=("node", "link")):
    if e.tag == "node": N[e.get("id")] = (float(e.get("x")), float(e.get("y")))
    else: K[e.get("id")] = (e.get("from"), e.get("to"))
    e.clear()
def bearing(l):
    p, q = (N[z] for z in K[l.split()[0]]); return np.arctan2(q[1] - p[1], q[0] - p[0])
m["b"] = m.links.map(bearing); XY = m[["x", "y"]].to_numpy(float)
def sdr(r):  # median of 2018 points within 35 m of the segment, parallel to it
    A, B = np.array([r.x1, r.y1]), np.array([r.x2, r.y2]); d = B - A
    t = np.clip((XY - A) @ d / (d @ d), .1, .9); dd = np.hypot(*(A + t[:, None] * d - XY).T)
    q = m[(dd < 35) & (np.abs(np.sin(m.b - np.arctan2(d[1], d[0]))) < .45)]; return (q.sdr.median(), *q.iloc[(q.sdr - q.sdr.median()).abs().argmin()][["links", "heavy"]]) if len(q) else (np.nan, "", 0)
a["s"], a["links"], a["heavy"] = zip(*[sdr(r) for r in a.itertuples()]); k = a.dropna(subset=["s"]).reset_index(drop=True)
R = lambda p, s: np.sqrt(((p - s) ** 2).mean()) / s.mean() * 100
h, s = np.log(k.pojazdy_h.to_numpy()), np.log(k.s.to_numpy()); I = range(len(k))
fit = lambda h, s, deg: np.polyfit(h, s, 1) if deg else (1, (s - h).mean())
loo = lambda deg: np.array([np.exp(np.dot(fit(np.delete(h, i), np.delete(s, i), deg), (h[i], 1))) for i in I])
print(f"labels {n0}, read ok {len(a)}, matched {len(k)}; peak/SDR median {100 * np.median(k.pojazdy_h / k.s):.1f}%")
for nm, p in (("mean only", np.array([np.exp(np.delete(s, i).mean()) for i in I])), ("factor", loo(0)), ("power", loo(1))): print(f"leave-one-out {nm}: %RMSE {R(p, k.s):.0f}")
b, c = fit(h, s, 1); print(f"SDR = {np.exp(c):.0f} * h^{b:.2f}, r = {np.corrcoef(h, s)[0, 1]:.2f}")
# target for pipeline/background_od.py (extra=): light vehicles per day on the 2018 section (heavy share of 2018), duplicates averaged
t = k.assign(light=np.exp(c + b * h) * (1 - k.heavy.astype(float) / k.s)).groupby("links").light.mean().round(0).reset_index()
t.to_csv("scenarios/lodz/validation/atlas2009_cel.csv", index=False, lineterminator="\n"); print("target sections", len(t))
for nm, d in (("N1", "reports/L8_kalibracja/walidacja_l8p_s4711"), ("A5", "reports/A5_tlo/walidacja_a5_s4711")):
    w = pd.read_csv(d + "/mapa2018_model.csv"); dd, ii = cKDTree(w[["x", "y"]]).query(k[["x", "y"]], k=6); z = []
    for r, u, j in zip(k.itertuples(), dd, ii):
        q = w.iloc[j][(u < 250) & (np.abs(np.log(w.iloc[j].sdr / r.s)) < .05)]
        if len(q): z.append((r.s, np.exp(c + b * np.log(r.pojazdy_h)), q.model.iloc[0]))
    z = np.array(z); print(f"{nm}: {len(z)} points, %RMSE model {R(z[:, 2], z[:, 0]):.0f}, atlas {R(z[:, 1], z[:, 0]):.0f}, geometric mean of both {R(np.sqrt(z[:, 1] * z[:, 2]), z[:, 0]):.0f}")
plt.style.use("dark_background"); f, x = plt.subplots(figsize=(8, 7.6)); x.scatter(k.pojazdy_h, k.s, s=26, color="#5ec8f2", alpha=.85)
g = np.array([k.pojazdy_h.min(), k.pojazdy_h.max()]); x.plot(g, np.exp(c) * g ** b, color="#ffb454", lw=2, label=f"dopasowanie: SDR = {np.exp(c):.0f} · h^{b:.2f}")
x.set(xscale="log", yscale="log", xlabel="Atlas 2009: pojazdy 7:30–8:30", ylabel="Mapa akustyczna 2018: pojazdy na dobę", title=f"Stare natężenia szczytu wobec doby z 2018 r. ({len(k)} odcinków)"); x.legend(); x.grid(alpha=.2)
f.text(.02, .012, "Jak czytać: punkt = odcinek ulicy; X = liczba z mapy w Atlasie Miasta Łodzi (P-64), Y = natężenie dobowe z mapy akustycznej 2018.\nOsie logarytmiczne. Linia = funkcja przeliczająca godzinę z 2009 r. na dobę z 2018 r. Im dalej od linii, tym gorzej przelicza się\nstary pomiar. Źródło: Atlas Miasta Łodzi P-64, mapa akustyczna 2018; skrypt reports/atlas_p64/porownanie.py", fontsize=7.5)
f.tight_layout(rect=(0, .07, 1, 1)); f.savefig("reports/atlas_p64/porownanie.png", dpi=130)
