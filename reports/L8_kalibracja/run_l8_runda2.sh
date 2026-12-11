#!/usr/bin/env bash
# L8 runda 2, krok 3: runy 10% x 50 it. po kolei (RAM: nigdy dwa naraz). Z katalogu repo.
# Krok 0 (L7 seed 1): ta sama komenda co run_base10.sh z --config:global.randomSeed=1, output/lodz_10pct_l7_s1.
J="/c/Program Files/java25/bin/java"
JAR=matsim/matsim-example-project-0.0.1-SNAPSHOT.jar
run() {  # sieć(N0|N1) seed
  n=$1; s=$2; O=output/lodz_10pct_l8_${n}_s$s
  net=$([ $n == N0 ] && echo network_l7.xml.gz || echo network_l8_n1.xml.gz)
  rm -rf $O
  "$J" -Xmx9g -jar $JAR run --config scenarios/lodz/config_10pct.xml --output $O --iterations 50 --config:global.randomSeed=$s \
    --config:network.inputNetworkFile=$net --config:plans.inputPlansFile=plans_l8_${n}_10pct.xml.gz \
    --config:vehicles.vehiclesFile=plans_l8_${n}_10pct_vehicles.xml.gz > $O.log 2>&1
  test -s $O/output_links.csv.zst && echo "ok $O" || echo "BRAK $O"
}
run N1 4711; run N1 1; run N0 4711
