"""L8 diagnoza: skład natężenia modelu na przekrojach mapy 2018 wg rodzaju agenta (pierwsza litera id pojazdu) i klasy OSM.
Użycie: uv run python -W ignore reports/L8_kalibracja/diag_zrodla.py <output_dir> <out.json>"""
import gzip, io, json, re, sys
from collections import Counter
from pathlib import Path
import pandas as pd, zstandard
from lxml import etree

d, out = Path(sys.argv[1]), sys.argv[2]
typ = {}
for _, el in etree.iterparse(gzip.open("scenarios/lodz/network.xml.gz"), tag="link"):
    typ[el.get("id")] = {x.get("name"): x.text for x in el.iter("attribute")}.get("type")
    el.clear()
v = pd.read_csv("scenarios/lodz/validation/walidacja_2018.csv", keep_default_na=False)
v = v[(v.in_city.astype(str) == "True") & (v.links != "")]
link_cls = {}
for r in v.itertuples():
    ls = r.links.split()
    ts = {typ[l] for l in ls}
    if len(ts) == 1 and next(iter(ts)) in ("primary", "secondary", "tertiary"):
        for l in ls:
            link_cls[l] = next(iter(ts))
cnt = Counter()
pat = re.compile(r'type="entered link" link="([^"]+)" vehicle="(.)')
with zstandard.ZstdDecompressor().stream_reader(open(d / "output_events.xml.zst", "rb")) as f:
    for line in io.TextIOWrapper(f, encoding="utf-8"):
        m = pat.search(line)
        if m and m[1] in link_cls:
            cnt[(link_cls[m[1]], m[2])] += 1
df = pd.Series(cnt).unstack(fill_value=0)
rep = (df.div(df.sum(axis=1), axis=0)).round(3).to_dict("index")
json.dump(rep, open(out, "w"), indent=1)
print(df); print(json.dumps(rep, indent=1))
