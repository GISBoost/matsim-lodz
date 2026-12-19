"""Who passes given counters in a run: class (id prefix) and origin/destination zone, from output_plans selected routes."""
import sys, io, json, collections, zstandard, pandas as pd
from lxml import etree
from shapely.geometry import shape, Point
from shapely import STRtree
run, counters = sys.argv[1], sys.argv[2].split(",")
cl = pd.read_csv("scenarios/lodz/validation/liczniki_linki.csv")
target = {r.link: str(r.nr) for r in cl.itertuples() if str(r.nr) in counters}
L = pd.read_csv(io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(open(f"{run}/output_links.csv.zst", "rb"))), sep=";", usecols=["link", "to_node", "geometry"])
from shapely import wkt
mid = {r.link: wkt.loads(r.geometry).interpolate(0.5, normalized=True) for r in L.itertuples()}
hz = json.load(open("scenarios/lodz/demand/hex_zones.geojson", encoding="utf-8"))["features"]
geoms = [shape(f["geometry"]) for f in hz]; names = [f["properties"]["zone"] for f in hz]; tree = STRtree(geoms)
bz = pd.read_csv("scenarios/lodz/demand/border_zones.csv"); border = dict(zip(bz.link, "B:" + bz.road.str.split().str[0]))
def zone(l):
    if l in border: return border[l]
    p = mid[l]; i = tree.query(p, predicate="within")
    return names[i[0]] if len(i) else f"X{int(p.x//10000)}_{int(p.y//10000)}"
res = collections.Counter(); od = {c: collections.Counter() for c in counters}
ctx = etree.iterparse(zstandard.ZstdDecompressor().stream_reader(open(f"{run}/output_plans.xml.zst", "rb")), tag="person")
for _, p in ctx:
    pid = p.get("id"); cls = pid[0]
    for plan in p.iterfind("plan"):
        if plan.get("selected") != "yes": continue
        for r in plan.iterfind("leg/route"):
            if r.get("type") != "links" or not r.text: continue
            ls = r.text.split()
            hit = {target[l] for l in ls if l in target}
            for c in hit:
                res[(c, cls)] += 1; od[c][(zone(r.get("start_link")), zone(r.get("end_link")), cls)] += 1
    p.clear()
    while p.getprevious() is not None: del p.getparent()[0]
obs = cl.drop_duplicates("nr").set_index(cl.drop_duplicates("nr").nr.astype(str))
for c in counters:
    tot = sum(v for (cc, _), v in res.items() if cc == c)
    print(f"\n== {c} {obs.loc[c,'droga']} {obs.loc[c,'nazwa'][:60]} fit={obs.loc[c,'fit']} obs SDR={obs.loc[c,'sdr']:.0f}  model legs(10%)={tot} x10={tot*10}")
    print("  by class:", {k: v * 10 for (cc, k), v in sorted(res.items()) if cc == c})
    for (o, d, k), v in od[c].most_common(12): print(f"   {o:>10} -> {d:<10} {k} {v*10}")
