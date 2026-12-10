"""L8 diagnoza: czy domyślna przepustowość na pas (Supersonic) mieści natężenia z danych Mapy akustycznej 2018.
Dla przekrojów w Łodzi z jedną linią 2018 i linkami jednej klasy OSM: średnie natężenie godzinowe pory dnia 6-18 (LD + 2,5·CD,
ciężkie w pce jak D20) na kierunek (ZAŁOŻENIE: podział 50/50) i na pas, wobec capacity/pas linku MATSim.
Użycie: uv run python -W ignore reports/L8_kalibracja/diag_przepustowosc.py <out.json>"""
import gzip, json, sys
import numpy as np, pandas as pd
from lxml import etree

L = {f["attributes"]["OBJECTID"]: f["attributes"] for f in json.load(open("data/raw/halas/akustyczna2018_drogi.json", encoding="utf-8"))["features"]}
net = {}
for _, el in etree.iterparse(gzip.open("scenarios/lodz/network.xml.gz"), tag="link"):
    a = el.find("attributes")
    t = [x.text for x in a if x.get("name") == "type"] if a is not None else []
    net[el.get("id")] = (t[0] if t else "?", float(el.get("permlanes")), float(el.get("capacity")))
    el.clear()
v = pd.read_csv("scenarios/lodz/validation/walidacja_2018.csv", keep_default_na=False)
v = v[(v.lines == 1) & (v.in_city.astype(str) == "True") & (v.links != "")]
rows = []
for r in v.itertuples():
    ls = r.links.split()
    ts = {net[l][0] for l in ls}
    if len(ts) != 1 or len(ls) != 2:
        continue  # jedna klasa, dwa kierunki
    a = L[r.oid]
    lanes = np.mean([net[l][1] for l in ls])
    rows.append(dict(type=ts.pop(), lanes=lanes, cap_lane=np.mean([net[l][2] / net[l][1] for l in ls]),
                     flow_dir_lane=(a["LD"] + 2.5 * a["CD"]) / 2 / lanes))
d = pd.DataFrame(rows)
rep = {}
for t, q in d.groupby("type"):
    rep[t] = {"n": len(q), "cap_na_pas_model": float(q.cap_lane.median()),
              "natezenie_6_18_na_kier_pas_mediana": round(float(q.flow_dir_lane.median())),
              "p90": round(float(q.flow_dir_lane.quantile(0.9))), "max": round(float(q.flow_dir_lane.max())),
              "udzial_powyzej_cap": round(float((q.flow_dir_lane > q.cap_lane).mean()), 3)}
json.dump(rep, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print(json.dumps(rep, indent=1, ensure_ascii=False))
