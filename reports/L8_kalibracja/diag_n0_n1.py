"""L8: wpływ przepustowości HCM (N1) na rozkład ruchu samych agentów (runy bez tła 10%, iteracja 30, linkstats HRS0-24avg).
Suma natężeń na przekrojach mapy 2018 w Łodzi wg klasy OSM: N1/N0 i udział w pomiarze. Runy przerwane w it. 35 (decyzja użytkownika).
Użycie: uv run python -W ignore reports/L8_kalibracja/diag_n0_n1.py <out.json> [iteracja=30]"""
import gzip, json, sys
IT = int(sys.argv[2]) if len(sys.argv) > 2 else 30
import pandas as pd
from lxml import etree

typ = {}
for _, el in etree.iterparse(gzip.open("scenarios/lodz/network.xml.gz"), tag="link"):
    typ[el.get("id")] = {x.get("name"): x.text for x in el.iter("attribute")}.get("type")
    el.clear()
vol = {}
for n in ("N0", "N1"):
    ls = pd.read_csv(f"output/lodz_od_10pct_{n}/ITERS/it.{IT}/{IT}.linkstats.txt.zst", sep="\t", usecols=["LINK", "HRS0-24avg"], dtype={"LINK": str})
    vol[n] = ls.set_index("LINK")["HRS0-24avg"] / 0.1
v = pd.read_csv("scenarios/lodz/validation/walidacja_2018.csv", keep_default_na=False)
v = v[(v.in_city.astype(str) == "True") & (v.links != "")]
rows = []
for r in v.itertuples():
    ls = r.links.split()
    ts = {typ[l] for l in ls}
    if len(ts) == 1 and next(iter(ts)) in ("primary", "secondary", "tertiary"):
        rows.append(dict(cls=ts.pop(), sdr=r.sdr, **{n: sum(vol[n].get(l, 0) for l in ls) for n in vol}))
d = pd.DataFrame(rows)
g = d.groupby("cls")[["sdr", "N0", "N1"]].sum()
rep = {c: {"n": int((d.cls == c).sum()), "agenci_N0_do_pomiaru": round(g.N0[c] / g.sdr[c], 3), "agenci_N1_do_pomiaru": round(g.N1[c] / g.sdr[c], 3),
           "N1_do_N0": round(g.N1[c] / g.N0[c], 3)} for c in g.index}
json.dump(rep, open(sys.argv[1], "w"), indent=1)
print(json.dumps(rep, indent=1))
