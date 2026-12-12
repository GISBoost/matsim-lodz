"""L8 (lanes): network variants from N1 with bus lanes removed and capacity per lane by number of lanes (A) or by Polish road class (B).

Usage: uv run python pipeline/net_lanes.py <in_network.xml.gz> <linki.csv from reports/L8_kalibracja/pasy/audyt_pasow.py> <out.xml.gz> <A|B|B2>
Only speed_group E links of type primary|secondary|tertiary (+_link); capacity = car lanes x value x (2 if length < 50 m), as CreateNetwork (D11).
A: veh/h/lane for 1 / 2 / 3+ car lanes = 1100 / 812 / 778. 2 and 3+ = D11 value 855 x HCM 2000 lane utilisation 0.95 / 0.91;
   1100 = ASSUMPTION (s0 1900 x g/C 0.58), lower bound from the 2018 map FIT half: p95 peak on 1-lane secondary 1006 (obciazenie_pasa.py).
B: primary / secondary / tertiary = 1110 / 925 / 740 = 1850 (GDDKiA 2019 vol. II tab. 5.4, 80 km/h) x 0.6 / 0.5 / 0.4 (WR-D-23 tab. 5.2.1, urban, at-grade
   junctions). ASSUMPTION: primary = class GP, secondary = G, tertiary = Z (WRONG for about half of primary and secondary in Lodz, see
   reports/L8_kalibracja/pasy/pasy.md section 4: use BDOT10k classes instead); the factors are applied to capacity, WR-D-23 applies them to limit volumes.
B2: values of B by official class from BDOT10k (bdot_klasy.csv next to linki.csv): GP / G / Z; other or missing class = as B (ASSUMPTION).
   Also two-way roads tagged lanes=1 (0.5 lane per direction) get 1 lane where BDOT10k width >= 5.5 m (2 x 2.75 m, ASSUMPTION; centre line
   seen on the orthophoto for class G roads DW715 and DW716), all speed groups.
"""
import csv
import gzip
import sys
from pathlib import Path

from lxml import etree

src, links, dst, variant = sys.argv[1:]
A, B = {1: 1100, 2: 812, 3: 778}, {"primary": 1110, "secondary": 925, "tertiary": 740}
CLASS = {"GP": 1110, "G": 925, "Z": 740}


def bus_lanes(r):
    for k in ("bus:lanes", "psv:lanes"):
        if r[k]:
            return sum(x == "designated" for x in r[k].split("|"))
    return 0


bus = {r["link"]: n for r in csv.DictReader(open(links, encoding="utf-8")) if (n := bus_lanes(r))}
bdot = {r["link"]: r for r in csv.DictReader(open(Path(links).with_name("bdot_klasy.csv"), encoding="utf-8"))} if variant == "B2" else {}
tree = etree.parse(gzip.open(src))
stat = {"links": 0, "bus": 0, "half_lane": 0, "class_changed": 0}
for link in tree.iter("link"):
    a = {e.get("name"): e.text for e in link.iter("attribute")}
    t = (a.get("type") or "").replace("_link", "")
    b = bdot.get(link.get("id"), {})
    if t in B and float(link.get("permlanes")) == 0.5 and float(b.get("szer") or 0) >= 5.5:
        link.set("permlanes", "1.0")
        link.set("capacity", repr(2 * float(link.get("capacity"))))
        stat["half_lane"] += 1
    if a.get("speed_group") != "E" or t not in B:
        continue
    n = float(link.get("permlanes"))
    if link.get("id") in bus:
        n = max(1.0, n - bus[link.get("id")])
        link.set("permlanes", repr(n))
        stat["bus"] += 1
    value = A[min(3, max(1, int(n)))] if variant == "A" else CLASS.get(b.get("bdot"), B[t])
    stat["class_changed"] += variant != "A" and value != B[t]
    link.set("capacity", repr(n * value * (2 if float(link.get("length")) < 50 else 1)))
    stat["links"] += 1
assert stat["bus"] and stat["links"] > 10000 and (variant != "B2" or stat["half_lane"] and stat["class_changed"]), stat
with open(dst, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as g:
    tree.write(g, xml_declaration=True, encoding="UTF-8", doctype=tree.docinfo.doctype)
print(variant, stat)
