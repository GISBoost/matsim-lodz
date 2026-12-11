"""M2 (L8): network variant with new capacity per lane for urban streets (speed_group E), without rebuilding from OSM.

Usage: uv run python pipeline/net_capacity.py <in_network.xml.gz> <out_network.xml.gz> <primary> <secondary> <tertiary>
Same rule as CreateNetwork.setSpeed (D11): capacity = permlanes x value [veh/h/lane] x (2 if length < 50 m), only for links
with speed_group E and type primary|secondary|tertiary (with or without _link). Everything else is copied unchanged.
Check: with 855 855 760 on network_l8_n1.xml.gz the capacities are identical to the input (printed as max_diff).
"""
import gzip
import sys

from lxml import etree

src, dst, *vals = sys.argv[1:]
CAP = dict(zip(("primary", "secondary", "tertiary"), map(float, vals)))
tree = etree.parse(gzip.open(src))
n, diff = 0, 0.0
for link in tree.iter("link"):
    a = {e.get("name"): e.text for e in link.iter("attribute")}
    t = (a.get("type") or "").replace("_link", "")
    if a.get("speed_group") == "E" and t in CAP:
        new = float(link.get("permlanes")) * CAP[t] * (2 if float(link.get("length")) < 50 else 1)
        diff = max(diff, abs(new - float(link.get("capacity"))))
        link.set("capacity", repr(new))
        n += 1
with open(dst, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as g:
    tree.write(g, xml_declaration=True, encoding="UTF-8", doctype=tree.docinfo.doctype)
print(f"links changed: {n}, max_diff vs input: {diff:.3f}")
