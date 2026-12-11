#!/usr/bin/env bash
# L8 M2 (SPSA capacity, He et al. 2020) and M3 (Cadyts, Flötteröd et al. 2011). From repo root, PYTHONIOENCODING=utf-8.
# Steps one by one; MATSim runs never in parallel (RAM). Warm start = output of the N1 + CV background run (L8 round 2).
set -e
J="/c/Program Files/java25/bin/java"
JAR=matsim/matsim-example-project-0.0.1-SNAPSHOT.jar
PY="uv run python -W ignore"
WARM=output/lodz_10pct_l8_N1_s4711
step=${1:-all}

if [[ $step == build ]]; then  # jar with cadyts-integration + smoke test
  (cd matsim && JAVA_HOME="/c/Program Files/java25" ./mvnw -B -q package -DskipTests)
  rm -rf output/smoke && "$J" -jar $JAR run --config scenarios/smoke/config.xml --output output/smoke > output/smoke.log 2>&1
  $PY pipeline/check_events.py output/smoke/output_events.xml.zst --expect-car-legs 20
fi

if [[ $step == spsa_test ]]; then $PY pipeline/spsa_capacity.py reports/L8_kalibracja/spsa_test $WARM test=1; fi
if [[ $step == spsa ]]; then $PY pipeline/spsa_capacity.py reports/L8_kalibracja/spsa $WARM K=8 ITERS=20; fi

if [[ $step == spsa_runs ]]; then  # final theta, full 50 it. x 2 seeds from fresh plans (same as round 2 N1 runs)
  read p s t < <(uv run python -c "import json;print(*json.load(open('reports/L8_kalibracja/spsa/spsa.json'))['hist'][-1]['theta'])")
  $PY pipeline/net_capacity.py scenarios/lodz/network_l8_n1.xml.gz scenarios/lodz/network_l8_spsa.xml.gz $p $s $t
  for seed in 4711 1; do
    O=output/lodz_10pct_l8_spsa_s$seed; rm -rf $O
    "$J" -Xmx9g -jar $JAR run --config scenarios/lodz/config_10pct.xml --output $O --iterations 50 --config:global.randomSeed=$seed \
      --config:network.inputNetworkFile=network_l8_spsa.xml.gz --config:plans.inputPlansFile=plans_l8_N1_10pct.xml.gz \
      --config:vehicles.vehiclesFile=plans_l8_N1_10pct_vehicles.xml.gz > $O.log 2>&1
  done
fi

if [[ $step == cadyts_test || $step == cadyts ]]; then  # NET=network file (default N1); control run = same without cadyts
  it=$([ $step == cadyts_test ] && echo 2 || echo 50)
  O=output/lodz_10pct_l8_cadyts_${NETTAG:-N1}_s4711$([ $step == cadyts_test ] && echo _test); rm -rf $O
  "$J" -Xmx9g -jar $JAR run --config scenarios/lodz/config_10pct.xml --output $O --iterations $it --config:global.randomSeed=4711 \
    --config:network.inputNetworkFile=${NET:-network_l8_n1.xml.gz} --config:plans.inputPlansFile=plans_l8_N1_10pct.xml.gz \
    --config:vehicles.vehiclesFile=plans_l8_N1_10pct_vehicles.xml.gz \
    --config:counts.inputCountsFile=counts_fit_10pct.xml.gz --config:counts.countsScaleFactor=1 \
    --config:cadytsCar.startTime=0 --config:cadytsCar.endTime=86399 --config:cadytsCar.writeAnalysisFile=true > $O.log 2>&1
fi
