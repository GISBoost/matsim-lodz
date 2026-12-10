# L6: ruch tła Łodzi (estymacja O-D, D5, D6)

Odtworzenie (z katalogu repo, `PYTHONIOENCODING=utf-8`):

```bash
bash reports/L6_tlo/run_r1.sh      # 3 runy bez tła (seedy 4711, 1, 2), 1%, 50 iteracji, ok. 8 min każdy (plany plans_l5_1pct)
R="output/lodz_od_1pct_s4711 output/lodz_od_1pct_s1 output/lodz_od_1pct_s2"
uv run python -W ignore pipeline/background_od.py 30 l6_lcv $R cls=lcv
uv run python -W ignore pipeline/background_od.py 30 l6_heavy $R cls=heavy
uv run python -W ignore pipeline/od_warnings.py reports/L6_tlo/warn_l6 lcv=scenarios/lodz/demand/background_od_l6_lcv.csv heavy=scenarios/lodz/demand/background_od_l6_heavy.csv
```

Metoda jak w Kutnie (D19–D21): macierz a priori grawitacyjna (τ = 30 min, wagi: budynki strefy, strefy graniczne wg GPR), korekta mnożnikowa do celów = pomiar − model bez tła na licznikach dopasowania. Różnice wobec Kutna: liczniki GPR 2025 + SMH 2022 (`liczniki_linki.csv`, 1/3 odłożona do walidacji, D5), Łódź w heksach 3 km (D6), trasy swobodne w scipy.

Wyniki: [l6.md](l6.md).
