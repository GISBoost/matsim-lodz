"""A1h: mapy Łodzi model kontra pomiary (GPR 2025, SMH 2022, mapa akustyczna 2018), lekkie i ciężkie, plansza + arkusz centrum.

Użycie: uv run python -W ignore reports/A1h/mapa_pomiary.py <output_runu> <katalog_walidacji_runu> <katalog_wyjścia> [tag]
Model sieci: pojazdy z eventów ostatniej iteracji (entered link, h… = ciężkie) × 1/flowCapacityFactor, suma obu kierunków
(para węzłów), jeden seed. Punkty: liczniki_model.csv i mapa2018_model.csv z walidacja_lodz.py (średnia seedów runu).
"""
import gzip
import io
import re
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import zstandard
from lxml import etree

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LogNorm

plt.style.use("dark_background")
RUN, VAL, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
TAG = sys.argv[4] if len(sys.argv) > 4 else RUN.name
OUT.mkdir(parents=True, exist_ok=True)
ROADS = {"motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link", "secondary_link"}

# --- sieć ---------------------------------------------------------------------------------------------------------
nodes, links = {}, []
with gzip.open("scenarios/lodz/network.xml.gz", "rb") as f:
    for _, el in etree.iterparse(f, tag=("node", "link")):
        if el.tag == "node":
            nodes[el.get("id")] = (float(el.get("x")), float(el.get("y")))
        else:
            t = {x.get("name"): x.text for x in el.iter("attribute")}.get("type")
            if t in ROADS:
                links.append((el.get("id"), el.get("from"), el.get("to"), t))
        el.clear()
L = pd.DataFrame(links, columns=["link", "a", "b", "type"])

# --- natężenia modelu na linkach (cache) --------------------------------------------------------------------------
cache = Path("output") / f"a1h_vol_{TAG}.csv"  # cache poza repo (wyniki CSV)
if not cache.exists():
    s = float(etree.parse(str(RUN / "output_config.xml")).find(".//module[@name='qsim']/param[@name='flowCapacityFactor']").get("value"))
    li, he = {}, {}
    pat = re.compile(r'type="entered link" link="([^"]+)" vehicle="([^"]+)"')
    with zstandard.ZstdDecompressor().stream_reader(open(RUN / "output_events.xml.zst", "rb")) as f:
        for line in io.TextIOWrapper(f, encoding="utf-8"):
            if (m := pat.search(line)):
                d = he if m[2].startswith("h") else li
                d[m[1]] = d.get(m[1], 0) + 1
    pd.DataFrame({"light": pd.Series(li, dtype=float), "heavy": pd.Series(he, dtype=float)}).fillna(0).div(s).rename_axis("link").to_csv(cache)
V = pd.read_csv(cache, dtype={"link": str}).set_index("link")
L["light"], L["heavy"] = L.link.map(V.light).fillna(0), L.link.map(V.heavy).fillna(0)
L["key"] = [tuple(sorted(p)) for p in zip(L.a, L.b)]
U = L.groupby("key").agg(light=("light", "sum"), heavy=("heavy", "sum"), type=("type", "first")).reset_index()  # oba kierunki
U["seg"] = [[nodes[k[0]], nodes[k[1]]] for k in U.key]

# --- pomiary ------------------------------------------------------------------------------------------------------
c = pd.read_csv(VAL / "liczniki_model.csv", dtype={"nr": str})
m = pd.read_csv(VAL / "mapa2018_model.csv")
m["obs_l"], m["obs_h"], m["mod_l"], m["mod_h"] = m.sdr - m.heavy, m.heavy, m.model - m.model_h, m.model_h
city = gpd.read_file("scenarios/lodz/area/gmina.geojson").to_crs(2180)

STYLE = {"GPR": dict(marker="o", s=90), "SMH": dict(marker="s", s=80)}
NORM = {"l": LogNorm(1000, 60000), "h": LogNorm(50, 6000)}
RN = LogNorm(0.25, 4)


def panel_net(ax, k):
    col = U.light if k == "l" else U.heavy
    q = U[col > 0].sort_values("light" if k == "l" else "heavy")
    v = (q.light if k == "l" else q.heavy).to_numpy()
    lw = 0.3 + 3.2 * np.sqrt(v / v.max())
    ax.add_collection(LineCollection(list(q.seg), colors=plt.cm.plasma(NORM[k](np.clip(v, NORM[k].vmin, NORM[k].vmax))), linewidths=lw))


def panel_obs(ax, k):
    ax.add_collection(LineCollection(list(U.seg), colors="#333333", linewidths=0.3))
    ax.scatter(m.x, m.y, c=m[f"obs_{k}"], cmap="plasma", norm=NORM[k], s=6, lw=0)
    for src, st in STYLE.items():
        q = c[c.src == src]
        ax.scatter(q.E, q.N, c=q[f"obs_{k}"], cmap="plasma", norm=NORM[k], edgecolors="white", linewidths=0.6, zorder=3, **st)


def panel_ratio(ax, k, labels):
    ax.add_collection(LineCollection(list(U.seg), colors="#333333", linewidths=0.3))
    r = (m[f"mod_{k}"] / m[f"obs_{k}"]).where(m[f"obs_{k}"] > 0)
    ax.scatter(m.x, m.y, c=r.clip(0.25, 4), cmap="RdBu_r", norm=RN, s=7, lw=0)
    for src, st in STYLE.items():
        for fit, ec, lw in ((True, "white", 1.4), (False, "#00ff66", 1.8)):
            q = c[(c.src == src) & (c.fit == fit) & (c[f"obs_{k}"] > 0)]
            rr = (q[f"mod_{k}"] / q[f"obs_{k}"]).clip(0.25, 4)
            ax.scatter(q.E, q.N, c=rr, cmap="RdBu_r", norm=RN, edgecolors=ec, linewidths=lw, zorder=3, **st)
            if labels:
                for x, y, n, v in zip(q.E, q.N, q.nr, q[f"mod_{k}"] / q[f"obs_{k}"]):
                    ax.annotate(f"{n} {v:.2f}", (x, y), xytext=(5, 4), textcoords="offset points", fontsize=7, color="white", zorder=4)


def frame(ax, box, title):
    city.boundary.plot(ax=ax, color="#888888", lw=0.8)
    ax.set_xlim(box[0], box[2]); ax.set_ylim(box[1], box[3]); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=11)


def sheet(k, box, name, labels):
    cls = "lekkie" if k == "l" else "ciężkie"
    fig, axs = plt.subplots(1, 3, figsize=(24, 9))
    panel_net(axs[0], k); frame(axs[0], box, f"Model {TAG}: {cls}, poj./dobę (oba kierunki)")
    panel_obs(axs[1], k); frame(axs[1], box, f"Pomiary: {cls}, poj./dobę")
    panel_ratio(axs[2], k, labels); frame(axs[2], box, f"Model / pomiar: {cls}")
    for ax, (cm, nrm, lab) in zip((axs[1], axs[2]), (("plasma", NORM[k], "poj./dobę"), ("RdBu_r", RN, "model / pomiar (log)"))):
        fig.colorbar(plt.cm.ScalarMappable(norm=nrm, cmap=cm), ax=ax, fraction=0.035, pad=0.01, label=lab)
    fig.text(0.01, 0.01, "Jak czytać: lewy panel = natężenie modelu na drogach (kolor i grubość, skala log jak w środkowym), środkowy = pomiary w tej samej skali, "
             "prawy = model/pomiar (czerwony: model za dużo, niebieski: za mało, biały: zgodnie).\nKółko = GPR 2025, kwadrat = SMH 2022 (maj–czerwiec), "
             "kropka = mapa akustyczna 2018 (szara linia = sieć). Prawy panel: biała obwódka = punkt dopasowania estymacji tła, zielona = walidacja. "
             f"Szara linia gruba = granica Łodzi. Lekkie mapy 2018 = SDR − ciężkie. Skrypt: reports/A1h/mapa_pomiary.py, run {TAG}.",
             fontsize=9, va="bottom")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(OUT / f"mapa_{name}_{'lekkie' if k == 'l' else 'ciezkie'}.png", dpi=110)
    plt.close(fig)


xb = city.total_bounds
FULL = (xb[0] - 7000, xb[1] - 9000, xb[2] + 5000, xb[3] + 5000)  # z S14, Pabianicami i A1
CENTRE = (527000, 427500, 540000, 438500)
for k in ("l", "h"):
    sheet(k, FULL, "lodz", labels=False)
    sheet(k, CENTRE, "centrum", labels=True)
print("ok", OUT)
