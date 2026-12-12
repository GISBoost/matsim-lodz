"""Links of network N1 (linki.csv) with the true road course from OSM instead of the MATSim node-to-node chord. EPSG:2180, axes E, N."""
import gzip
import osmium, pandas as pd
from lxml import etree
from pyproj import Transformer
from shapely.geometry import LineString

CL = ["motorway", "trunk", "primary", "secondary", "tertiary"]


def load(csv="reports/L8_kalibracja/pasy/linki.csv", net="scenarios/lodz/network_l8_n1.xml.gz", pbf="data/raw/osm/lodzkie-261015.osm.pbf"):
    L = pd.read_csv(csv, low_memory=False, dtype={"way": str}); L = L[L.kl.isin(CL) | (L.typ == "unclassified")].reset_index(drop=True)
    ft = {e.get("id"): (e.get("from"), e.get("to")) for _, e in etree.iterparse(gzip.open(net), tag="link")}
    want = set(L.way.dropna()); W = {}; bad = 0

    class H(osmium.SimpleHandler):
        def way(self, w):
            if str(w.id) in want: W[str(w.id)] = [(str(n.ref), n.lon, n.lat) for n in w.nodes]
    H().apply_file(pbf, locations=True)
    tr = Transformer.from_crs(4326, 2180, always_xy=True); g = []
    L["ch"] = [LineString([(r.x0, r.y0), (r.x1, r.y1)]) for r in L.itertuples()]
    for r in L.itertuples():
        a, b = ft[r.link]; w = W.get(r.way) or []; ids = [n[0] for n in w]
        c = [(i, j) for i in range(len(ids)) if ids[i] == a for j in range(len(ids)) if ids[j] == b and i != j]
        if not c: bad += 1; g.append(r.ch); continue
        i, j = min(c, key=lambda q: abs(q[0] - q[1])); s = w[i:j + 1] if i < j else w[j:i + 1][::-1]
        g.append(LineString(tr.transform(p[1], p[2]) for p in s))
    L["g"] = g; print("linki bez geometrii OSM:", bad, "z", len(L))
    return L
