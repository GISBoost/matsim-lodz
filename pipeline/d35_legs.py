"""Cache car legs of selected plans: cls, start, end, route tt, dist, counters hit (cls/pair type per counter)."""
import sys, zstandard, pickle, pandas as pd
from lxml import etree
run, out = sys.argv[1], sys.argv[2]
cl = pd.read_csv("scenarios/lodz/validation/liczniki_linki.csv", dtype={"nr": str, "link": str})
T = cl.groupby("link").nr.agg(list).to_dict(); keys = set(T)
sec = lambda s: sum(int(a) * b for a, b in zip(s.split(":"), (3600, 60, 1))) if s and s != "undefined" else None
rows = []
for _, p in etree.iterparse(zstandard.ZstdDecompressor().stream_reader(open(f"{run}/output_plans.xml.zst", "rb")), tag="person"):
    pid = p.get("id")
    for plan in p.iterfind("plan"):
        if plan.get("selected") != "yes": continue
        for leg in plan.iterfind("leg"):
            r = leg.find("route")
            if leg.get("mode") not in ("car", "truck", "freight") or r is None or r.get("type") != "links" or not r.text: continue
            hit = keys.intersection(r.text.split())
            rows.append((pid, r.get("start_link"), r.get("end_link"), sec(r.get("trav_time")), float(r.get("distance")), tuple(sorted({n for l in hit for n in T[l]}))))
    p.clear()
    while p.getprevious() is not None: del p.getparent()[0]
pd.DataFrame(rows, columns=["pid", "s", "e", "tt", "dist", "hit"]).to_pickle(out)
print(len(rows))
