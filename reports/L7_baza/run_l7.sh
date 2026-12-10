#!/usr/bin/env bash
# L7: run bazowy MVP 0.1, 1%, 50 iteracji, 3 seedy MATSim (4711, 1, 2) równolegle po 4 wątki. Z katalogu repo.
# Wejścia: scenarios/lodz/config_1pct.xml (plany plans_l7_1pct.xml.gz z tłem i pojazdy).
J="/c/Program Files/java25/bin/java"
for s in 4711 1 2; do
  rm -rf "output/lodz_1pct_s$s"
  "$J" -Xmx4g -jar matsim/matsim-example-project-0.0.1-SNAPSHOT.jar run --config scenarios/lodz/config_1pct.xml \
    --output "output/lodz_1pct_s$s" --iterations 50 --config:global.randomSeed=$s \
    --config:global.numberOfThreads=4 --config:qsim.numberOfThreads=4 > "output/lodz_1pct_s$s.log" 2>&1 &
done
wait
for s in 4711 1 2; do test -s "output/lodz_1pct_s$s/output_links.csv.zst" && echo "seed $s ok" || echo "seed $s BRAK WYNIKU"; done
