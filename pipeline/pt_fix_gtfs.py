"""PT (D8): kopia GTFS bez przystanków o współrzędnych (0, 0) i ich wierszy stop_times (data/raw bez zmian).

GTFS ZDiT 2026-12-08 ma 3 takie przystanki (3878, 3879, 3880, Kalinowskiego): po transformacji do EPSG:2180 trafiały na
(-1,65 mln, -5,3 mln) i dawały absurdalne linki pseudo-sieci. Kurs omija usunięty przystanek (jedzie do następnego); współrzędnych
nie zgadujemy. Użycie: uv run python pipeline/pt_fix_gtfs.py <wejście.zip> <wyjście.zip>
"""
import io
import sys
import zipfile

import pandas as pd

src, dst = sys.argv[1], sys.argv[2]
zin = zipfile.ZipFile(src)
stops = pd.read_csv(zin.open("stops.txt"), dtype=str, keep_default_na=False)
bad = set(stops.stop_id[(stops.stop_lat.astype(float).abs() < 1e-6) & (stops.stop_lon.astype(float).abs() < 1e-6)])
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for n in zin.namelist():
        if n in ("stops.txt", "stop_times.txt"):
            d = pd.read_csv(zin.open(n), dtype=str, keep_default_na=False)
            d = d[~d.stop_id.isin(bad)]
            buf = io.StringIO()
            d.to_csv(buf, index=False, lineterminator="\n")
            zout.writestr(n, buf.getvalue())
        else:
            zout.writestr(n, zin.read(n))
print("usunięte przystanki (0, 0):", sorted(bad))
