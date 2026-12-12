"""A0/A3 checks on a modes run. usage: check_run.py <output_dir> [out.json]
- boardings: PersonEntersPtVehicle events (last-iteration events)
- stuck events, mode shares of main legs (selected plans), car legs of carAvail=never persons (by test group tg)"""
import collections, gzip, json, sys, os
import zstandard
from lxml import etree

d = sys.argv[1]
res = {}
# events
ev = next(p for p in (f"{d}/output_events.xml.zst", f"{d}/output_events.xml.gz") if os.path.exists(p))
op = (lambda p: zstandard.ZstdDecompressor().stream_reader(open(p, "rb"))) if ev.endswith("zst") else (lambda p: gzip.open(p, "rb"))
types = collections.Counter(); board = 0; stuck = []
with op(ev) as f:
    for _, el in etree.iterparse(f, tag="event"):
        t = el.get("type"); types[t] += 1
        if t == "PersonEntersPtVehicle":  # custom event type of MATSim 2026 for passengers boarding transit vehicles
            board += 1
        if t == "stuckAndAbort":
            stuck.append((el.get("person"), float(el.get("time")), el.get("legMode"), el.get("link")))
        el.clear()
res["boardings"] = board
res["stuck_persons"] = stuck[:50]
res["stuckAndAbort"] = types.get("stuckAndAbort", 0)
# plans
modes = collections.Counter(); nv = collections.defaultdict(collections.Counter)
pl = next(p for p in (f"{d}/output_plans.xml.zst", f"{d}/output_plans.xml.gz") if os.path.exists(p))
with op(pl) as f:
    for _, p in etree.iterparse(f, tag="person"):
        at = {a.get("name"): a.text for a in p.iter("attribute")}
        sel = [pl for pl in p.findall("plan") if pl.get("selected") == "yes"][0]
        ms = [l.get("mode") for l in sel.findall("leg")]
        if at.get("subpopulation") == "person":
            for m in ms: modes[m] += 1
            if at.get("carAvail") == "never":
                g = at.get("tg", "?")
                nv[g]["persons"] += 1
                nv[g]["car_legs"] += sum(m == "car" for m in ms)
                nv[g]["persons_with_car"] += any(m == "car" for m in ms)
        p.clear()
res["leg_modes_person_subpop"] = dict(modes)
res["never_agents"] = {k: dict(v) for k, v in nv.items()}
print(json.dumps(res, indent=1))
if len(sys.argv) > 2: json.dump(res, open(sys.argv[2], "w"), indent=1)
