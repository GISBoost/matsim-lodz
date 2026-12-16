# a1d: godziny wyjazdu dom → praca wg GBR (D24)

Łańcuch jak w A1c C3–C4: plany z `day_dep_rake = "gbr"`, potem stałe trybów (ASC), tło z eventów kalibracji, run `a5.yml` i bramka D23 wobec C4b. Źródło planów: [przegląd, profil dobowy](../przeglad/przeglad_2026-12-15.md#profil-dobowy-2026-12-16).

## Stałe trybów (run GHA 49776298385, 2026-12-16)

`asc.yml` full, berlin7, start `A1c_cele/c3_b7/asc.json`, krok 1,5, plany `plans_a1d_10pct` (zimny start). 8 rund × 50 it., potem przebiegi potwierdzające ze stałymi po rundzie 8 (`asc/asc.json`: car 1,501, ride −3,691, pt 0,062, bike −1,744).

| mieszkańcy, % podróży | car | ride | pt | walk | bike | maks. błąd |
|---|---|---|---|---|---|---|
| cel S2 | 46 | 12 | 20 | 16 | 6 | |
| confirm 4711 | 46,7 | 11,9 | 19,8 | 15,9 | 5,7 | 0,74 pp |
| confirm 1 | 46,1 | 12,1 | 19,8 | 16,1 | 5,9 | 0,14 pp |
| C4b (dla porównania) | 47,0 | 11,7 | 19,8 | 15,7 | 5,9 | 1,0 pp |

- Udziały w ±1 pp celu w obu seedach.
- Stuck: 2 nogi pt mieszkańców w każdym seedzie. Test lokalny 2 iteracji miał ich 32, co wynikało z zimnego startu, a nie z błędu.
- Historia rund: `asc/history.csv`. Pliki analizy: `asc/analyze_confirm_*.json`.

## Tło (2026-12-16)

- Ruch bez tła policzony z eventów obu przebiegów potwierdzających (`nobg_links.py`).
- Lekkie: `background_od.py 15 a1d_lcv … cls=lcv prior=all cv=5 taus=15,30,60`. Wybrano τ = 15 przy 3 iteracjach; macierz ma 414,9 tys. podróży/dobę (C4: 413,2 tys.).
- Ciężkie: bez zmian (`a1c_c4_heavy`, C4b).
- `od_warnings`: brak flag (S1 4,05, S2 12,3%), plik `od_warnings_a1d.json`.
- Plany: mieszkańcy ze stanu kalibracji a1d (`state-S2-cal2/plans_next`) i nowe tło. Pliki: `plans_a1d_bg_10pct`, `plans_a1d_bg_N1_10pct_vehicles`.

## Run nocny (2026-12-16)

Test lokalny 2 iteracji: rc 0, 2 utknięte nogi pt, auto 42% (ciepły start). Run GHA [49898247491](https://github.com/GISBoost/matsim-lodz/actions/runs/49898247491): `a5.yml` full (50 it., seedy 4711 i 1), stałe `reports/A1d/asc/asc.json`, berlin7. Następnie walidacja z autobusami, bramka D23 wobec C4b, profil dobowy i TomTom ponownie (ok. 263 zapytań).
