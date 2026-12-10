"""L8 diagnoza: iloraz model/pomiar na przekrojach mapy 2018 wg klasy OSM linku i odległości od centrum (run L7 1%).
Użycie: uv run python -W ignore reports/L8_kalibracja/diag_klasy.py <walidacja_dir> <out.json>"""
import gzip, json, sys
import numpy as np, pandas as pd
from lxml import etree
from pathlib import Path

vd, out = Path(sys.argv[1]), sys.argv[2]
typ = {}
for _, el in etree.iterparse(gzip.open("scenarios/lodz/network.xml.gz"), tag="link"):
    a = el.find("attributes")
    t = [x.text for x in a if x.get("name") == "type"] if a is not None else []
    typ[el.get("id")] = (t[0] if t else "?", float(el.get("capacity")) / float(el.get("permlanes")), float(el.get("freespeed")))
    el.clear()
m = pd.read_csv(vd / "mapa2018_model.csv")
v = pd.read_csv("scenarios/lodz/validation/walidacja_2018.csv", keep_default_na=False)
m = m.merge(v[["oid", "links"]], on="oid")
m["type"] = m.links.str.split().map(lambda ls: max((typ[l][0] for l in ls), key=["residential", "unclassified", "tertiary", "secondary", "primary", "trunk", "motorway"].index if True else None) if all(typ[l][0] in ["residential", "unclassified", "tertiary", "secondary", "primary", "trunk", "motorway"] for l in ls) else typ[ls[0]][0])
m["r_km"] = np.hypot(m.x - 532300, m.y - 431300) / 1000  # ok. plac Wolności w EPSG:2180
def agg(g):
    return pd.Series({"n": len(g), "sum_model_vs_sum_pomiar": g.model.sum() / g.sdr.sum(), "mediana_ilorazu": (g.model / g.sdr).median(),
                      "pct_rmse": float(np.sqrt(((g.model - g.sdr) ** 2).mean()) / g.sdr.mean() * 100), "sdr_srednie": g.sdr.mean()})
rep = {"wg_klasy": m.groupby("type").apply(agg).round(3).to_dict("index"),
       "wg_odleglosci_km": m.groupby(pd.cut(m.r_km, [0, 2, 4, 6, 8, 20])).apply(agg).round(3).rename(index=str).to_dict("index"),
       "cap_per_lane_by_type": pd.DataFrame(typ.values(), columns=["t", "cpl", "fs"]).groupby("t").cpl.median().to_dict()}
json.dump(rep, open(out, "w"), indent=1, ensure_ascii=False)
print(json.dumps(rep, indent=1, ensure_ascii=False))
