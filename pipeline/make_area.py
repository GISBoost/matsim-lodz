"""L2: granica Łodzi (gmina.geojson) i obszaru sieci (ŁOM + bufor; powiat.geojson = gminy ŁOM, D2) z geometrii BREC 2021.

Wejście: data/raw/brec/gml/AreaStatisticalUnit_10.xml (EPSG:4258).
Wyjście (EPSG:2180, osie E,N): scenarios/lodz/area/{gmina,powiat,network_area}.geojson
oraz network_area.wkt dla konwertera Java.
"""
import json
import tomllib
from pathlib import Path

import pyogrio

cfg = tomllib.loads(Path("config/lodz.toml").read_text(encoding="utf-8"))["area"]
out = Path("scenarios/lodz/area")
out.mkdir(parents=True, exist_ok=True)

df = pyogrio.read_dataframe("data/raw/brec/gml/AreaStatisticalUnit_10.xml",
                            columns=["LocationString", "thematicId|ThematicIdentifier|identifier"])
df["teryt"] = df["LocationString"].astype(str).str.zfill(7)
df["unit_id"] = df["thematicId|ThematicIdentifier|identifier"].astype(str)
rej = df[df["unit_id"].str.len() == 6].to_crs("EPSG:2180")  # rejony; obwody (7 cyfr) pokrywają ten sam obszar

gmina = rej[rej["teryt"].isin(cfg["city_brec"])]  # Łódź = 5 delegatur w BREC
powiat = rej[rej["teryt"].str.startswith(tuple(cfg["teryt_lom"]))]  # D2: gminy ŁOM
g_geom, p_geom = gmina.union_all(), powiat.union_all()
area_geom = p_geom.buffer(cfg["network_buffer_m"])

stats = {"rejony_gmina": len(gmina), "rejony_powiat": len(powiat),
         "gminy_teryt_w_powiecie": sorted(powiat["teryt"].unique()),
         "gmina_km2": round(g_geom.area / 1e6, 2), "powiat_km2": round(p_geom.area / 1e6, 2),
         "network_area_km2": round(area_geom.area / 1e6, 2),
         "network_area_bounds_EN": [round(v) for v in area_geom.bounds],
         "buffer_m": cfg["network_buffer_m"]}
from pyproj import Transformer
from shapely.geometry import Point
assert len(set(gmina["teryt"])) == 5 and len(set(powiat["teryt"].str[:6]) - set(gmina["teryt"].str[:6])) == 26, stats  # 5 delegatur + 26 gmin ŁOM
# plac Wolności w Łodzi 19,4560 E / 51,7766 N (WGS84, oś lon, lat) -> EPSG:2180; zamiana osi by to złamała
assert g_geom.contains(Point(*Transformer.from_crs(4326, 2180, always_xy=True).transform(19.4560, 51.7766))), "osie E,N?"

import geopandas as gpd
for name, geom in [("gmina", g_geom), ("powiat", p_geom), ("network_area", area_geom)]:
    gpd.GeoSeries([geom], crs="EPSG:2180").to_file(out / f"{name}.geojson", driver="GeoJSON")
(out / "network_area.wkt").write_text(area_geom.simplify(10).wkt)
# miasta (TERYT rodzaj 1 = gm. miejska, 4 = miasto w gm. miejsko-wiejskiej, 9 = delegatura Łodzi): obszar zabudowany dla prędkości (Kutno D13/D23)
towns = powiat[powiat["teryt"].str[-1].isin(["1", "4", "9"])]
(out / "towns.wkt").write_text(towns.union_all().simplify(5).wkt)
stats["towns_teryt"] = sorted(towns["teryt"].unique())
Path("reports/L2_siec/area.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False))
print(json.dumps(stats, indent=2, ensure_ascii=False))
