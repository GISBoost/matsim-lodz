"""L5: budynki BDOT10k (OT_BUBD_A) pięciu powiatów ŁOM w jednym GPKG (wejście plans.py i errands.py: domy D28, cele wyjść).

Wejście: data/raw/bdot10k/{1061,1006,1008,1020,1021}_GPKG.zip (data/manifest.csv). Zip czytany bez rozpakowania (vsizip).
Wyjście: scenarios/lodz/bdot/OT_BUBD_A_lom.gpkg (EPSG:2180 jak źródło). Kolumny jak w BDOT; LOKALNYID unikalne (sprawdzane).
Użycie: uv run python -W ignore pipeline/bdot_lom.py
"""
from pathlib import Path

import pandas as pd
import pyogrio

POW = ["1061", "1006", "1008", "1020", "1021"]
COLS = ["LOKALNYID", "KATEGORIAISTNIENIA", "FUNKCJAOGOLNABUDYNKU", "PRZEWAZAJACAFUNKCJABUDYNKU", "LICZBAKONDYGNACJI"]
out = Path("scenarios/lodz/bdot/OT_BUBD_A_lom.gpkg")
out.parent.mkdir(parents=True, exist_ok=True)
parts = []
for p in POW:
    g = pyogrio.read_dataframe(f"/vsizip/data/raw/bdot10k/{p}_GPKG.zip/PL.PZGiK.340.BDOT10k.{p}__OT_BUBD_A.gpkg", columns=COLS, encoding="utf-8")
    assert g.crs.to_epsg() == 2180, (p, g.crs)
    g["powiat"] = p
    parts.append(g)
    print(p, len(g))
b = pd.concat(parts, ignore_index=True)
assert b.LOKALNYID.is_unique, "powtórzone LOKALNYID między powiatami"
pyogrio.write_dataframe(b, out, layer="OT_BUBD_A")
print("razem", len(b), "->", out)
print(b.PRZEWAZAJACAFUNKCJABUDYNKU.value_counts().head(8).to_string())
