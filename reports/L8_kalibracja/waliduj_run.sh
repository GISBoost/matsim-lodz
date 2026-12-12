#!/usr/bin/env bash
# Walidacja runu 10% jak walidacja_base10: waliduj_run.sh <output_runu> <nazwa>. Z katalogu repo, PYTHONIOENCODING=utf-8.
R=$1; V=reports/L8_kalibracja/walidacja_$2; PY="uv run python -W ignore"
$PY pipeline/check_events.py $R/output_events.xml.zst > /tmp/chk_$2.json 2>&1; mkdir -p $V; cp /tmp/chk_$2.json $V/check.json
$PY pipeline/walidacja_lodz.py $R $V > /dev/null
$PY reports/L8_kalibracja/diag_klasy.py $V $V/diag_klasy.json > /dev/null
$PY pipeline/queues.py $R reports/L8_kalibracja/queues_$2 > /dev/null; cp reports/L8_kalibracja/queues_$2.json $V/queues.json
# natężenia linków (100%) do ponownej walidacji bez eventów: artefakty GHA ich nie mają (ERRORS 9); gitignored
$PY -c "import sys;sys.argv=['x'];sys.path.insert(0,'reports/L8_kalibracja')
from porownanie_v2 import volumes;import pandas as pd
pd.Series(volumes('$R'),name='vol_100pct').rename_axis('link').to_csv('$V/link_volumes.csv.gz')"
