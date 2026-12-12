"""L8 M3: mapa korekt Cadyts (średni offset kosztu linku 6-20 h w ostatniej iteracji) i liczniki bez Cadyts / z Cadyts.
Użycie: uv run python -W ignore reports/L8_kalibracja/cadyts_korekty.py <N.linkCostOffsets.xml> <walidacja_bazy> <walidacja_cadyts> <out_prefix>"""
import gzip
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lxml import etree

plt.style.use("dark_background")
xml, base, cad, out = sys.argv[1:]
off = {e.get("key"): np.mean([float(x) for x in e.get("value").split()][6:20]) for e in etree.parse(xml).iter("entry")}
c = pd.read_csv("scenarios/lodz/validation/liczniki_linki.csv", dtype={"nr": str, "link": str})
o = c[c.link.isin(off)].assign(offset=lambda d: d.link.map(off)).groupby("nr").agg(offset=("offset", "mean"), E=("E", "first"), N=("N", "first"))
rd = lambda d, s: pd.read_csv(f"{d}/liczniki_model.csv", dtype={"nr": str}).assign(**{s: lambda q: q.mod_l + q.mod_h, "obs": lambda q: q.obs_l + q.obs_h}).set_index("nr")
b, k = rd(base, "bez"), rd(cad, "z")
t = o.drop(columns=["E", "N"]).join(b[["droga", "E", "N", "obs", "bez"]]).join(k[["z"]]).dropna(subset=["E"])
t.sort_values("offset").round(2).to_csv(out + ".csv", lineterminator="\n")
print(f"offsety != 0: {sum(abs(v) > 1e-6 for v in off.values())}/{len(off)}"); print(t.sort_values("offset").round(2).to_string())
city = __import__("geopandas").read_file("scenarios/lodz/area/gmina.geojson")
fig, ax = plt.subplots(figsize=(10, 9)); city.boundary.plot(ax=ax, color="0.5", lw=0.8)
m = t.offset.abs().quantile(0.95)
s = ax.scatter(t.E, t.N, c=t.offset, cmap="coolwarm", vmin=-m, vmax=m, s=20 + 60 * (t.offset.abs() / m).clip(upper=1))
for n, r in t.loc[t.offset.abs().nlargest(12).index].iterrows():
    ax.annotate(n, (r.E, r.N), fontsize=8, xytext=(4, 4), textcoords="offset points")
fig.colorbar(s, label="średni offset 6-20 h [jednostki score]", shrink=0.6); ax.set_aspect("equal"); ax.set_title("Cadyts: korekty na licznikach dopasowania", fontsize=11)
ax.set_xlabel("E [m], EPSG:2180"); ax.set_ylabel("N [m]")
fig.text(0.01, 0.01, "Jak czytać: punkt = licznik użyty w Cadyts. Czerwony = Cadyts dopłaca za przejazd (model bez korekty ma tam za mało pojazdów), niebieski = karze\n"
         "(za dużo). Duża korekta wskazuje miejsce, gdzie sieć, popyt albo przypięcie licznika nie zgadza się z pomiarem. Źródła: GPR 2025, SMH 2022.\n"
         "Skrypt: reports/L8_kalibracja/cadyts_korekty.py.", fontsize=7.5)
fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(out + ".png", dpi=120)
