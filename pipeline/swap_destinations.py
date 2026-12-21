"""D38e: warm start with new destinations. Residents (dp...) keep the selected plan of the calibrated state (activity types, end times,
leg modes), but activity places (x, y, link) come from newly built plans; routes and interaction activities are dropped, MATSim reroutes.
ERRORS 43: a cold start of dp loses the calibrated mode shares. Other persons are copied unchanged.
  uv run python -I pipeline/swap_destinations.py <plans from swap_background.py> <new plans.xml.gz> <out.xml.gz> [prefix=dp]"""
import gzip, sys
from collections import Counter
from lxml import etree

src, new, out = sys.argv[1:4]
PREFIX = sys.argv[4] if len(sys.argv) > 4 else "dp"


def persons(path):
    with gzip.open(path, "rb") as f:
        for _, p in etree.iterparse(f, tag="person"):
            yield p
            p.clear()


def main_acts(plan):
    return [a for a in plan.findall("activity") if not a.get("type").endswith(" interaction")]


places = {}
for p in persons(new):
    if p.get("id").startswith(PREFIX):
        places[p.get("id")] = [(a.get("type"), a.get("x"), a.get("y"), a.get("link")) for a in main_acts(p.find("plan[@selected='yes']") if p.find("plan[@selected='yes']") is not None else p.find("plan"))]

st = Counter()
with open(out, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as o:
    o.write(b'<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE population SYSTEM "http://www.matsim.org/files/dtd/population_v6.dtd">\n<population>\n')
    for p in persons(src):
        pid = p.get("id")
        if pid.startswith(PREFIX):
            plan = p.find("plan[@selected='yes']")
            acts, legs = main_acts(plan), []
            kids = list(plan)
            for i, a in enumerate(acts[:-1]):   # trip mode = routingMode of the first leg after the activity (walk access legs carry it)
                j = kids.index(a) + 1
                legs.append(kids[j].find("attributes/attribute[@name='routingMode']").text if kids[j].find("attributes/attribute[@name='routingMode']") is not None else kids[j].get("mode"))
            pl = places[pid]
            assert [a.get("type") for a in acts] == [q[0] for q in pl], pid
            # new places change MATSim's subtours (by location), so a home-to-home tour with car or bike gets that mode on all legs,
            # as in day_plans.py; otherwise SubtourModeChoice stops on "a mix of chain- and non-chainbased modes" (run 50781210039)
            start = 0
            for q in range(len(legs)):
                if acts[q + 1].get("type") != "home":
                    continue
                tm = "car" if "car" in legs[start:q + 1] else "bike" if "bike" in legs[start:q + 1] else None
                if tm:
                    st["legs_forced"] += sum(m != tm for m in legs[start:q + 1])
                    legs[start:q + 1] = [tm] * (q + 1 - start)
                start = q + 1
            for q in p.findall("plan"):
                p.remove(q)
            np_ = etree.SubElement(p, "plan", selected="yes")
            for i, a in enumerate(acts):
                e = etree.SubElement(np_, "activity", type=a.get("type"), link=pl[i][3], x=pl[i][1], y=pl[i][2])
                for k in ("end_time", "max_dur"):
                    if a.get(k):
                        e.set(k, a.get(k))
                if i < len(legs):
                    etree.SubElement(np_, "leg", mode=legs[i])
            st["moved" if any((a.get("x"), a.get("y")) != (q[1], q[2]) for a, q in zip(acts, pl)) else "same"] += 1
            st["legs"] += len(legs)
            for m in legs:
                st["mode_" + m] += 1
        o.write(etree.tostring(p))
    o.write(b"</population>\n")
print(dict(st))
assert st["moved"] + st["same"] == len(places), (st, len(places))
