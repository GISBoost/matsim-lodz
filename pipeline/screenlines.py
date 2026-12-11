"""M1 (L8): screenline and cordon validation (He et al. 2020; Chen et al. 2007): sum of model vs sum of counts over the
count sections that cross a line, which is a more stable signal than single sections when counts are sparse.

Usage: uv run python -W ignore pipeline/screenlines.py <report_dir> <validation_dir> [<validation_dir> ...]
  validation_dir = output of pipeline/walidacja_lodz.py (liczniki_model.csv, mapa2018_model.csv); several = one column each.
Lines (EPSG:2180, built from scenarios/lodz/area/gmina.geojson, ZAŁOŻENIE, check in QGIS: screenlines.geojson):
  kordon_miasta   = city boundary shifted 1 km inwards (main entries to the city),
  kordon_centrum  = circle r = 2.5 km around Piotrkowska / al. Piłsudskiego (51.7592 N, 19.4580 E),
  przekroj_NS / przekroj_EW = straight lines through that point, clipped to the city.
A section crosses a line if any of its links (straight from-node -> to-node) intersects it at > 30 degrees; sections from the 2018 map
(two-way SDR) and GPR/SMH counts (light + heavy) are summed separately, because they are different datasets.
"""
import gzip
import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
from lxml import etree
from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.style.use("dark_background")
OUT, VDIRS = Path(sys.argv[1]), [Path(a) for a in sys.argv[2:]]
OUT.mkdir(parents=True, exist_ok=True)
VAL = Path("scenarios/lodz/validation")

city = gpd.read_file("scenarios/lodz/area/gmina.geojson").to_crs(2180).geometry.iloc[0]
cx, cy = Transformer.from_crs(4326, 2180, always_xy=True).transform(19.4580, 51.7592)
c = Point(cx, cy)
R = 30000
LINES = {"kordon_miasta": city.buffer(-1000).boundary, "kordon_centrum": c.buffer(2500).boundary,
         "przekroj_NS": LineString([(cx, cy - R), (cx, cy + R)]).intersection(city),
         "przekroj_EW": LineString([(cx - R, cy), (cx + R, cy)]).intersection(city)}

# link geometry: straight segment between nodes
nodes, links = {}, {}
for _, el in etree.iterparse(gzip.open("scenarios/lodz/network.xml.gz"), tag=("node", "link")):
    if el.tag == "node":
        nodes[el.get("id")] = (float(el.get("x")), float(el.get("y")))
    else:
        links[el.get("id")] = (el.get("from"), el.get("to"))
    el.clear()

# sections: id -> links
m18 = pd.read_csv(VAL / "walidacja_2018.csv", keep_default_na=False, dtype={"oid": str})
m18 = m18[(m18.links != "") & m18.in_city.astype(str).eq("True")]
sections = [("2018", r.oid, r.links.split()) for r in m18.itertuples()]
cl = pd.read_csv(VAL / "liczniki_linki.csv", dtype={"link": str, "nr": str})
sections += [("liczniki", nr, list(g.link)) for nr, g in cl.groupby("nr")]

segs, owner = [], []
for i, (_, _, ls) in enumerate(sections):
    for l in ls:
        if l in links:
            segs.append(LineString([nodes[links[l][0]], nodes[links[l][1]]]))
            owner.append(i)
tree = STRtree(segs)


def crosses(seg, line):
    """True if seg crosses line at > 30 degrees (a road running along the line is not crossing it)."""
    p = seg.intersection(line)
    p = p if p.geom_type == "Point" else p.representative_point()
    d = line.project(p)
    a, b = line.interpolate(max(d - 5, 0)), line.interpolate(d + 5)
    u = np.subtract(b.coords[0], a.coords[0])
    s = np.subtract(seg.coords[-1], seg.coords[0])
    cos = abs(u @ s) / (np.linalg.norm(u) * np.linalg.norm(s) + 1e-9)
    return cos < np.cos(np.radians(30))


hits = {name: [j for j in tree.query(geom, predicate="intersects") if crosses(segs[j], geom)] for name, geom in LINES.items()}
crossing = {name: sorted({owner[j] for j in js}) for name, js in hits.items()}


def load(v):
    a = pd.read_csv(v / "mapa2018_model.csv", dtype={"oid": str}).set_index("oid")
    b = pd.read_csv(v / "liczniki_model.csv", dtype={"nr": str}).set_index("nr")
    obs = {("2018", k): x for k, x in a.sdr.items()} | {("liczniki", k): x for k, x in (b.obs_l + b.obs_h).items()}
    mod = {("2018", k): x for k, x in a.model.items()} | {("liczniki", k): x for k, x in (b.mod_l + b.mod_h).items()}
    fit = {("liczniki", k): bool(x) for k, x in b.fit.items()}
    return obs, mod, fit


rep, rows = {"lines": "ZAŁOŻENIE: see module docstring", "runs": {}}, []
for v in VDIRS:
    obs, mod, fit = load(v)
    r = {}
    for name, idx in crossing.items():
        for src in ("2018", "liczniki"):
            keys = [(src, sections[i][1]) for i in idx if sections[i][0] == src and (src, sections[i][1]) in obs]
            o = np.array([obs[k] for k in keys], float)
            m = np.array([mod[k] for k in keys], float)
            if not len(o) or o.sum() == 0:
                continue
            r[f"{name}|{src}"] = {"n": len(o), "obs_sum": round(o.sum()), "model_sum": round(m.sum()),
                                  "ratio": round(m.sum() / o.sum(), 3), "err_pct": round((m.sum() / o.sum() - 1) * 100, 1),
                                  "pct_rmse_sections": round(float(np.sqrt(((m - o) ** 2).mean()) / o.mean() * 100), 1),
                                  "n_fit": int(sum(fit.get(k, False) for k in keys))}
            rows.append({"run": v.name, "line": name, "src": src, **r[f"{name}|{src}"]})
    errs = [abs(x["err_pct"]) for x in r.values()]
    rep["runs"][v.name] = {"lines": r, "mean_abs_err_pct": round(float(np.mean(errs)), 1)}
(OUT / "screenlines.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
tab = pd.DataFrame(rows)
tab.to_csv(OUT / "screenlines.csv", index=False, lineterminator="\n")
gpd.GeoDataFrame({"line": list(LINES)}, geometry=list(LINES.values()), crs=2180).to_file(OUT / "screenlines.geojson", driver="GeoJSON")

# chart: model / count ratio per line and run + map of lines and crossing sections
fig, (ax, axm) = plt.subplots(1, 2, figsize=(17, 8.5), gridspec_kw={"width_ratios": [1.3, 1]})
labels = [f"{l}\n{s}" for l, s in tab[["line", "src"]].drop_duplicates().itertuples(index=False)]
keys = list(tab[["line", "src"]].drop_duplicates().itertuples(index=False))
w = 0.8 / len(VDIRS)
for k, v in enumerate(VDIRS):
    t = tab[tab.run == v.name].set_index(["line", "src"])
    vals = [t.ratio.get((l, s), np.nan) for l, s in keys]
    ax.bar(np.arange(len(keys)) + k * w, vals, w, label=v.name)
ax.axhline(1, color="0.7", lw=0.8, ls="--")
ax.axhspan(0.9, 1.1, color="0.3", alpha=0.4)
ax.set_xticks(np.arange(len(keys)) + w * (len(VDIRS) - 1) / 2, labels, fontsize=8)
ax.set_ylabel("suma model / suma pomiar")
ax.legend(fontsize=8)
ax.set_title("Kordony i przekroje Łodzi: suma natężeń modelu względem pomiarów", fontsize=10)
gpd.GeoSeries([city], crs=2180).boundary.plot(ax=axm, color="0.5", lw=0.8)
for (name, geom), col in zip(LINES.items(), ("#f18f01", "#d1495b", "#2e86ab", "#3ddc97")):
    gpd.GeoSeries([geom], crs=2180).plot(ax=axm, color=col, lw=1.6, label=name)
    pts = [segs[j].centroid for j in hits[name]]
    if pts:
        axm.scatter([p.x for p in pts], [p.y for p in pts], s=10, color=col)
axm.legend(fontsize=8, loc="lower left")
axm.set_axis_off()
axm.set_title("Linie (ZAŁOŻENIE) i przecinające je odcinki pomiarowe", fontsize=10)
fig.text(0.01, 0.01, "Jak czytać: słupki = suma natężeń modelu / suma pomiarów na odcinkach przecinających daną linię "
         "(2018 = mapa akustyczna, SDR dwukierunkowe; liczniki = GPR 2025 + SMH 2022, lekkie + ciężkie), kolor = run. "
         "Szare pasmo = ±10%. Mapa: przebieg linii i odcinki, które je przecinają.\nŹródło: walidacja_lodz.py (model × 1/próbka), "
         "skrypt pipeline/screenlines.py. Linie są ZAŁOŻENIEM (kordon 1 km od granicy, okrąg 2,5 km wokół Piotrkowskiej/Piłsudskiego).",
         fontsize=8, va="bottom")
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig(OUT / "screenlines.png", dpi=130)
print(tab.to_string(index=False))
print({k: x["mean_abs_err_pct"] for k, x in rep["runs"].items()})
