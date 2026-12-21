"""A5: plans for the run with the new background: residents and commuters from the calibrated state (asc.py plans_next.xml.gz, warm start,
the ASC were fitted on these plans), background (t...) and heavy (h...) from newly built plans. Checks that residents and commuters are the same people.
  uv run python -I pipeline/swap_background.py <state plans_next.xml.gz> <new plans.xml.gz> <new vehicles.xml.gz> <out.xml.gz> [more id prefixes from the new plans, e.g. dp]"""
import gzip, re, sys
from collections import Counter
from lxml import etree

BG = ("t", "h", "dR") + tuple(sys.argv[5:])  # D33: residents of the ŁOM ring (dR…) are new, taken from the new plans (cold start); D38: dp too when their destinations change
COMM = ("c", "o")  # D37: in- and out-commuters (car only, subpopulation stale_auto, no mode choice) also from the new plans: their border road changed


def persons(path):
    with gzip.open(path, "rb") as f:
        for _, p in etree.iterparse(f, tag="person"):
            yield p
            p.clear()


base, new, veh, out = sys.argv[1:5]
kept, added = set(), Counter()
with open(out, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as o:  # mtime=0: repeatable sha256
    o.write(b'<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE population SYSTEM "http://www.matsim.org/files/dtd/population_v6.dtd">\n<population>\n')
    for p in persons(base):
        if not p.get("id").startswith(BG):
            kept.add(p.get("id"))
            if not p.get("id").startswith(COMM):
                o.write(etree.tostring(p))
    other = set()
    for p in persons(new):
        if p.get("id").startswith(BG):
            added[p.get("id")[0]] += 1; o.write(etree.tostring(p))
        else:
            other.add(p.get("id"))
            if p.get("id").startswith(COMM):
                p.find("attributes/attribute[@name='subpopulation']").text = "stale_auto"
                added[p.get("id")[0]] += 1; o.write(etree.tostring(p))
    o.write(b"</population>\n")
with gzip.open(veh, "rt", encoding="utf-8") as f:
    vids = set(re.findall(r'<vehicle id="([^"]+)"', f.read()))
print("residents and commuters:", len(kept), "from new plans:", dict(added), "only in state:", len(kept - other), "only in new plans:", len(other - kept), "without vehicle:", len(kept - vids))
assert kept == other and kept <= vids
