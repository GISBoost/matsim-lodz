"""L8 (pasy): tagi lanes OSM vs permlanes sieci dla motorway/trunk/primary (+_link) oraz największe odchylenia natężeń (mapa 2018 v2, 2 seedy).
Użycie: uv run python -W ignore reports/L8_kalibracja/pasy/audyt_pasow.py  -> linki.csv (wszystkie linki), odchylenia.csv (przekroje 2018 zgrupowane po ulicy)"""
import gzip, math
from pathlib import Path
import numpy as np, osmium, pandas as pd
from lxml import etree

O = Path("reports/L8_kalibracja/pasy"); CL = ("motorway", "trunk", "primary")
nodes, rows = {}, []
for _, e in etree.iterparse(gzip.open("scenarios/lodz/network_l8_n1.xml.gz"), tag=("node", "link")):
    if e.tag == "node":
        nodes[e.get("id")] = (float(e.get("x")), float(e.get("y")))
    else:
        a = {x.get("name"): x.text for x in e.iter("attribute")}
        x0, y0 = nodes[e.get("from")]; x1, y1 = nodes[e.get("to")]
        rows.append(dict(link=e.get("id"), way=a.get("origid"), typ=a.get("type"), grp=a.get("speed_group"), dl=float(e.get("length")), pasy=float(e.get("permlanes")),
                         cap=float(e.get("capacity")), v=float(e.get("freespeed")) * 3.6, x0=x0, y0=y0, x1=x1, y1=y1))
    e.clear()
L = pd.DataFrame(rows); L["kl"] = L.typ.str.replace("_link", "")
L["dir"] = L.link.str[-1]  # f = zgodnie z geometrią drogi, r = przeciwnie
want = set(L[L.kl.isin(CL + ("secondary", "tertiary"))].way.dropna())
KEYS = ["name", "ref", "oneway", "junction", "lanes", "lanes:forward", "lanes:backward", "turn:lanes", "turn:lanes:forward", "turn:lanes:backward",
        "lanes:psv", "lanes:bus", "bus:lanes", "psv:lanes", "vehicle:lanes", "access:lanes", "motor_vehicle:lanes", "width"]
T = {}
class H(osmium.SimpleHandler):
    def way(self, w):
        if str(w.id) in want:
            T[str(w.id)] = {k: w.tags.get(k) for k in KEYS}
H().apply_file("data/raw/osm/lodzkie-261015.osm.pbf")
L = L.merge(pd.DataFrame.from_dict(T, orient="index").rename_axis("way").reset_index(), on="way", how="left")

def num(s):
    try: return float(str(s).split(";")[0])
    except ValueError: return np.nan
def osm_lanes(r):
    """Pasy w kierunku linku wg tagów; nan = brak danych w OSM (model ma wartość domyślną)."""
    one = r.oneway in ("yes", "1", "true", "-1") or r.junction in ("roundabout", "circular") or (r.typ == "motorway")
    n = num(r["lanes"]); s = num(r["lanes:forward"] if r["dir"] == "f" else r["lanes:backward"])
    if one: return n
    if s == s: return s
    o = num(r["lanes:backward"] if r["dir"] == "f" else r["lanes:forward"])
    return n - o if o == o and n == n else n / 2
L["osm"] = L.apply(osm_lanes, axis=1)
L["bus"] = L[["bus:lanes", "psv:lanes"]].apply(lambda r: any(isinstance(x, str) and "designated" in x for x in r), axis=1) | L["lanes:psv"].notna() | L["lanes:bus"].notna()
L.to_csv(O / "linki.csv", index=False, lineterminator="\n")
M = L[L.kl.isin(CL)]
print("km jezdni i tag lanes:"); print(M.groupby("typ").apply(lambda g: pd.Series({"linki": len(g), "km": g.dl.sum() / 1000, "km_z_tagiem": g.dl[g.osm.notna()].sum() / g.dl.sum(),
      "km_model=osm": g.dl[(g.pasy - g.osm).abs() < .01].sum() / max(g.dl[g.osm.notna()].sum(), 1), "km_bus": g.dl[g.bus].sum() / 1000})).round(2).to_string())
d = M[(M.pasy - M.osm).abs() > .01]
print("model != OSM:", len(d), "linków", round(d.dl.sum() / 1000, 1), "km"); print(d.groupby(["typ", "oneway", "lanes", "lanes:forward", "lanes:backward", "dir", "pasy", "osm"], dropna=False).dl.agg(["size", "sum"]).sort_values("sum", ascending=False).head(25).to_string())
print("brak tagu lanes:", M[M.osm.isna()].groupby(["typ", "grp", "oneway", "pasy"], dropna=False).dl.sum().div(1000).round(1).to_string())

# --- odchylenia 2018: przekroje zgrupowane po nazwie ulicy i wartości pomiaru --------------------------------------------
v = pd.read_csv("scenarios/lodz/validation/walidacja_2018.csv", dtype={"oid": str}, keep_default_na=False)
for s in ("s4711", "s1"):
    q = pd.read_csv(f"reports/L8_kalibracja/walidacja_v2_N1cv_{s}/mapa2018_model.csv", dtype={"oid": str}).drop_duplicates("oid").set_index("oid").model
    v[s] = v.oid.map(q)
v = v[v.s4711.notna() & (v.links != "")].copy(); v["m"] = (v.s4711 + v.s1) / 2
I = L.set_index("link"); ls = v.links.str.split()
v["main"] = ls.map(lambda q: max(q, key=lambda l: ({"motorway": 5, "trunk": 4, "primary": 3, "secondary": 2}.get(I.kl[l], 1), I.pasy[l])))
v["ulica"] = v.main.map(I.name if False else I["name"]).fillna(v.main.map(I["ref"])); v["kl"] = v.main.map(I.kl)
v["pasy_model"] = ls.map(lambda q: sum(I.pasy[l] for l in q)); v["pasy_osm"] = ls.map(lambda q: sum(I.osm[l] for l in q))
v["jezdnie"] = ls.map(len); v["cap"] = ls.map(lambda q: sum(I.cap[l] for l in q)); v["turn"] = ls.map(lambda q: any(isinstance(I[k][l], str) for l in q for k in ("turn:lanes", "turn:lanes:forward", "turn:lanes:backward")))
v["e2"] = (v.m - v.sdr) ** 2; v.drop(columns="in_city").to_csv(O / "przekroje.csv", index=False, lineterminator="\n")
p = v[v.kl.isin(CL)]
g = p.groupby(["kl", "ulica", "sdr"]).agg(n=("m", "size"), m=("m", "median"), pasy_model=("pasy_model", "median"), pasy_min=("pasy_model", "min"), pasy_max=("pasy_model", "max"),
      pasy_osm=("pasy_osm", "median"), e2=("e2", "sum"), x=("x", "median"), y=("y", "median")).reset_index()
g["ratio"] = g.m / g.sdr; g["poj_pas_pomiar"] = g.sdr / g.pasy_model; g["udz_bledu"] = g.e2 / p.e2.sum()
g.sort_values("e2", ascending=False).drop(columns="e2").round(3).to_csv(O / "odchylenia.csv", index=False, lineterminator="\n")
print(g.sort_values("e2", ascending=False).drop(columns="e2").head(25).round(2).to_string())
print("błąd a liczba pasów (primary):"); q = p[p.kl == "primary"]
print(q.groupby(q.pasy_model.round()).apply(lambda z: pd.Series(dict(n=len(z), suma=z.m.sum() / z.sdr.sum(), pct=np.sqrt(z.e2.mean()) / z.sdr.mean() * 100, pomiar_na_pas=z.sdr.mean() / z.pasy_model.mean()))).round(2).to_string())
