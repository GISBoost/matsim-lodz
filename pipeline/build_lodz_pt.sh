#!/bin/sh
# PT (D8): import techniczny GTFS ZDiT Łódź (z easy-GTFS-RT) do MATSim, bez agentów PT (jak Kutno scenarios/kutno_pt/).
# Uruchom z katalogu repo (Git Bash). Wymaga: uber-jar matsim/, scenarios/lodz/network.xml.gz, data/raw/gtfs/lodz_static_gtfs_2026-12-08.zip.
# Wynik: scenarios/lodz_pt/{transitSchedule,transitVehicles,network_pt}.xml.gz (pseudo-sieć PT: jeden link między przystankami).
set -e
JAR=${JAR:-matsim/matsim-example-project-0.0.1-SNAPSHOT.jar}
TMP=${TMP:-$(mktemp -d)}
DAY=2026-12-08   # wtorek, dzień archiwum statycznego GTFS w easy-GTFS-RT (feed ważny 2026-11-29 – 2027-12-31)
uv run python pipeline/pt_fix_gtfs.py data/raw/gtfs/lodz_static_gtfs_2026-12-08.zip "$TMP/zdit.zip"  # bez przystanków (0, 0)
"${JAVA:-/c/Program Files/java25/bin/java}" -Xmx6g -cp "$JAR" org.matsim.application.prepare.pt.CreateTransitScheduleFromGtfs \
  "$TMP/zdit.zip" --prefix zdit_ --date $DAY \
  --network scenarios/lodz/network.xml.gz --target-crs EPSG:2180 --name lodz_pt \
  --output "$TMP" --pseudo-network singleLinkBetweenStops
OUT=${OUT:-scenarios/lodz_pt}   # A0: OUT=scenarios/lodz_modes rebuilds on N1 without touching lodz_pt
mkdir -p "$OUT"
mv "$TMP/lodz_pt-transitSchedule.xml.gz" "$OUT"/transitSchedule.xml.gz
mv "$TMP/lodz_pt-transitVehicles.xml.gz" "$OUT"/transitVehicles.xml.gz
mv "$TMP/network-with-pt.xml.gz" "$OUT"/network_pt.xml.gz
