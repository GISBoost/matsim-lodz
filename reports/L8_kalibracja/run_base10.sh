#!/usr/bin/env bash
# L8 krok 1: baza L7 (te same macierze i parametry) na próbce 10%, 50 iteracji, seed 4711. Z katalogu repo.
J="/c/Program Files/java25/bin/java"
O=output/lodz_10pct_l7_s4711
rm -rf "$O"
"$J" -Xmx9g -jar matsim/matsim-example-project-0.0.1-SNAPSHOT.jar run --config scenarios/lodz/config_10pct.xml \
  --output "$O" --iterations 50 --config:global.randomSeed=4711 > "$O.log" 2>&1
test -s "$O/output_links.csv.zst" && echo "ok" || echo "BRAK WYNIKU"
