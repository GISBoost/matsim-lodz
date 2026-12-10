#!/usr/bin/env bash
# L6: runy bez tła (wejście estymacji O-D), 1%, 50 iteracji, 3 seedy MATSim (jak Kutno kutno_od). Z katalogu repo.
set -e
J="/c/Program Files/java25/bin/java"
for s in 4711 1 2; do
  rm -rf "output/lodz_od_1pct_s$s"
  "$J" -Xmx10g -jar matsim/matsim-example-project-0.0.1-SNAPSHOT.jar run --config scenarios/lodz/config_od_1pct.xml \
    --output "output/lodz_od_1pct_s$s" --iterations 50 --config:global.randomSeed=$s > "output/lodz_od_1pct_s$s.log" 2>&1
  echo "seed $s done"
done
