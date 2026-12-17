"""D26: work -> home departure hour from GBR Gdansk 2022, Raport 3a, Fig. 46 (p. 36), same method as Kutno pipeline/digitize_gbr.py.

The chart is vector: data points = segment ends of the curve; "praca - dom" = dashed line in the colour of "dom - praca" (legend order: solid / dashed
pairs). Y axis from the horizontal grid lines (0-65%, step 5). Check: the solid curve must reproduce config/departure_home_work_gbr2022.csv (+-0.15 pp).
  uv run python -I pipeline/digitize_gbr46.py [pdf]   -> config/departure_work_home_gbr2022.csv
"""
import csv, sys

import pymupdf

PDF = sys.argv[1] if len(sys.argv) > 1 else "../matsim-kutno/data/raw/gbr/GBR2022_raport3a.pdf"
BINS = [(0, 5)] + [(h, h + 1) for h in range(5, 20)] + [(20, 24)]
COLOR = [0.2, 0.396, 0.541]   # dom - praca / praca - dom

dr = pymupdf.open(PDF)[35].get_drawings()
chart = [x for x in dr if x["rect"].y1 < 340 and len(x["items"]) > 3 and x["color"]]
grid_y = sorted({i[1].y for g in chart if g["color"][0] > 0.8 for i in g["items"] if i[0] == "l" and abs(i[1].y - i[2].y) < 0.01})
assert len(grid_y) == 13, grid_y
step = (grid_y[-1] - grid_y[0]) / 12
y0 = grid_y[-1] + step
series = {}
for c in chart:
    if [round(v, 3) for v in c["color"]] == COLOR:
        pts = [c["items"][0][1]] + [i[-1] for i in c["items"]]
        assert len(pts) == len(BINS)
        series["dashed" if c["dashes"].startswith("[ ") else "solid"] = [round((y0 - p.y) / step * 5, 2) for p in pts]
ref = [float(r["share_pct"]) for r in csv.DictReader(open("config/departure_home_work_gbr2022.csv", encoding="utf-8"))]
assert max(abs(a - b) for a, b in zip(series["solid"], ref)) <= 0.15, (series["solid"], ref)
with open("config/departure_work_home_gbr2022.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["from_h", "to_h", "share_pct"]); w.writerows((a, b, s) for (a, b), s in zip(BINS, series["dashed"]))
print(dict(zip([f"{a}-{b}" for a, b in BINS], series["dashed"])), "suma", round(sum(series["dashed"]), 2))
