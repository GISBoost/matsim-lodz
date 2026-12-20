"""D37: free-flow travel time outside the network, between a border link and a gmina, on the OSM road graph of the voivodeship.

Graph: roads motorway ... tertiary with links, only nodes outside `interior` (a path may not cut through the model area), speed = class mean of the network.
Gminas outside the voivodeship: the last part from the edge of the graph is a straight line x detour at the speed of the road left at the edge."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

PBF = Path("data/raw/osm/lodzkie-261015.osm.pbf")
CACHE = Path("output/cache/border_roads.pkl")
CLASSES = ["motorway", "trunk", "primary", "secondary", "tertiary"]


def _roads():
    if CACHE.exists() and CACHE.stat().st_mtime >= PBF.stat().st_mtime:
        return pd.read_pickle(CACHE)
    import osmium
    from pyproj import Transformer
    rows = []
    keep = set(CLASSES) | {c + "_link" for c in CLASSES}
    for w in osmium.FileProcessor(PBF, osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(osmium.filter.KeyFilter("highway")):
        if not w.is_way() or w.tags["highway"] not in keep:
            continue
        hw = w.tags["highway"]
        one = w.tags.get("oneway") in ("yes", "1", "true") or hw.startswith("motorway") or w.tags.get("junction") == "roundabout"
        p = [(n.ref, n.lon, n.lat) for n in w.nodes if n.location.valid()]
        rows += [(*a, *b, hw.removesuffix("_link"), one) for a, b in zip(p, p[1:])]
    d = pd.DataFrame(rows, columns=["a", "ax", "ay", "b", "bx", "by", "cls", "one"])
    t = Transformer.from_crs(4326, 2180, always_xy=True)
    d["ax"], d["ay"] = t.transform(d.ax.values, d.ay.values)
    d["bx"], d["by"] = t.transform(d.bx.values, d.by.values)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    d.to_pickle(CACHE)
    return d


class Outside:
    def __init__(self, interior, v_class, detour):
        import shapely
        d = _roads()
        v = {c: v_class.get(c, v_class["secondary"]) for c in CLASSES}  # tertiary is not a border class: speed of secondary
        shapely.prepare(interior)
        d = d[~(shapely.contains_xy(interior, d.ax, d.ay) | shapely.contains_xy(interior, d.bx, d.by))]
        d = d.assign(s=np.hypot(d.ax - d.bx, d.ay - d.by) / d.cls.map(v))
        n = pd.concat([d[["a", "ax", "ay", "cls"]].set_axis(["id", "x", "y", "cls"], axis=1), d[["b", "bx", "by", "cls"]].set_axis(["id", "x", "y", "cls"], axis=1)])
        n = n.assign(v=n.cls.map(v)).sort_values("v", ascending=False).drop_duplicates("id").reset_index(drop=True)  # fastest road at the node
        ix = pd.Series(n.index, index=n.id)
        a, b, s = ix[d.a].to_numpy(), ix[d.b].to_numpy(), d.s.to_numpy()
        two = ~d.one.to_numpy()
        e = pd.DataFrame({"a": np.r_[a, b[two]], "b": np.r_[b, a[two]], "s": np.r_[s, s[two]]}).groupby(["a", "b"]).s.min().reset_index()
        self.g = csr_matrix((np.maximum(e.s, 1e-6), (e.a, e.b)), shape=(len(n), len(n)))
        self.n, self.detour, self.v_last, self.memo = n, detour, v["secondary"], {}
        self.tree = cKDTree(n[["x", "y"]])

    def times(self, x, y, in_voivodeship, links, inbound):
        """seconds gmina (x, y) -> border links (inbound) or border links -> gmina; links: outer end x, y of each border link"""
        k = 1 if not in_voivodeship else 0
        dist = np.hypot(self.n.x - x, self.n.y - y).to_numpy()
        last = dist * self.detour / (self.n.v.to_numpy() if k else self.v_last)
        g = self.g if inbound else self.g.T.tocsr()
        # virtual source joined to all graph nodes (outside the voivodeship) or to nodes within 5 km / the nearest one (inside)
        near = np.arange(len(dist)) if k else (np.flatnonzero(dist <= 5000) if (dist <= 5000).any() else np.array([dist.argmin()]))
        n = len(dist)
        h = csr_matrix((np.r_[g.data, np.maximum(last[near], 1e-6)], np.r_[g.indices, near], np.r_[g.indptr, g.indptr[-1] + len(near)]), shape=(n + 1, n + 1))
        t = dijkstra(h, directed=True, indices=n)[:n]
        d, j = self.tree.query(links)
        return np.where(d < 50, t[j], np.inf)  # border link end must lie on the graph
