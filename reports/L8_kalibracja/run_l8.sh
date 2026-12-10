#!/usr/bin/env bash
# L8: kalibracja na próbce 10% (D10-D12). Z katalogu repo, PYTHONIOENCODING=utf-8. Kroki osobno, każdy zostawia pliki.
# N0 = sieć L2-L7 (scenarios/lodz/network_l7.xml.gz), N1 = sieć z przepustowością HCM ulic miejskich (D11, scenarios/lodz/network_l8_n1.xml.gz; klucze capacity_lane odkomentowane).
set -e
J="/c/Program Files/java25/bin/java"
JAR=matsim/matsim-example-project-0.0.1-SNAPSHOT.jar
PY="uv run python -W ignore"
step=${1:-all}

if [[ $step == net || $step == all ]]; then  # sieć N1 (te same id linków, inne capacity)
  [ -f scenarios/lodz/network_l7.xml.gz ] || cp scenarios/lodz/network.xml.gz scenarios/lodz/network_l7.xml.gz
  (cd matsim && JAVA_HOME="/c/Program Files/java25" ./mvnw -B -q package -DskipTests)
  "$J" -Xmx10g -cp $JAR org.matsim.lodz.CreateNetwork data/raw/osm/lodzkie-261015.osm.pbf scenarios/lodz/area/network_area.wkt \
    scenarios/lodz/area/towns.wkt config/network.properties scenarios/lodz/network_l8_n1.xml.gz > output/l8_network.log 2>&1
  $PY pipeline/validate_network.py scenarios/lodz/network_l8_n1.xml.gz
fi

if [[ $step == nobg || $step == all ]]; then  # plany bez tła (przypięcie wg freespeed, więc te same dla N0 i N1) i runy bez tła
  $PY pipeline/plans.py scenarios/lodz/plans_l8_nobg_10pct.xml.gz 0.1 background_od= heavy_od=
  for n in N0 N1; do  # równolegle (ok. 30 tys. agentów, po 4 GB)
    net=$([ $n == N0 ] && echo network_l7.xml.gz || echo network_l8_n1.xml.gz)
    rm -rf output/lodz_od_10pct_$n
    "$J" -Xmx4g -jar $JAR run --config scenarios/lodz/config_od_10pct.xml --output output/lodz_od_10pct_$n --iterations 50 \
      --config:network.inputNetworkFile=$net --config:global.randomSeed=4711 > output/lodz_od_10pct_$n.log 2>&1 &
  done
  wait
fi

if [[ $step == od || $step == all ]]; then  # D10: tło dla wszystkich par, skala grup NNLS, iteracje i tau z CV 5-krotnej na licznikach dopasowania
  # trasy swobodne (length/freespeed) nie zależą od capacity, więc N0 i N1 różnią się tu tylko celami = pomiar - model bez tła
  for n in N0 N1; do
    for c in lcv heavy; do
      $PY pipeline/background_od.py 30 l8_${n}_$c output/lodz_od_10pct_$n cls=$c prior=all cv=5 taus=15,30,60 iters=150 rep=reports/L8_kalibracja
    done
  done
fi

if [[ $step == plans || $step == all ]]; then
  for n in N0 N1; do
    $PY pipeline/plans.py scenarios/lodz/plans_l8_${n}_10pct.xml.gz 0.1 \
      background_od=scenarios/lodz/demand/background_od_l8_${n}_lcv.csv heavy_od=scenarios/lodz/demand/background_od_l8_${n}_heavy.csv
  done
fi

if [[ $step == run || $step == all ]]; then
  for n in N0 N1; do
    net=$([ $n == N0 ] && echo network_l7.xml.gz || echo network_l8_n1.xml.gz)
    O=output/lodz_10pct_l8_${n}_s4711; rm -rf $O
    "$J" -Xmx9g -jar $JAR run --config scenarios/lodz/config_10pct.xml --output $O --iterations 50 --config:global.randomSeed=4711 \
      --config:network.inputNetworkFile=$net --config:plans.inputPlansFile=plans_l8_${n}_10pct.xml.gz \
      --config:vehicles.vehiclesFile=plans_l8_${n}_10pct_vehicles.xml.gz > $O.log 2>&1
  done
fi
