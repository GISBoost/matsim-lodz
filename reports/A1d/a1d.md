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

## Wyniki runu 49898247491 (2026-12-17)

Udziały mieszkańców (seed 4711 / 1): auto 46,7 / 46,4%, pt 19,6 / 19,8%, w ±1 pp S2. Walidacja z autobusami: `walidacja/`.

| %RMSE (FHWA) | C4b | a1d | rozrzut planów |
|---|---|---|---|
| lekkie GPR dopasowanie / walidacja | 25,3 / 29,9 | 25,1 / 29,9 | 0,3 pp |
| lekkie SMH dopasowanie / walidacja | 34,0 / 43,1 | 34,7 / 44,0 | 1,4 pp |
| ciężkie razem / SMH (walidacja) | 30,0 / 47,2 | 30,5 / 48,6 | 8,4 pp (SMH) |
| mapa 2018: %RMSE / mediana model/pomiar | 41,5 / 0,81 | 41,7 / 0,81 | |

**Bramka D23 zaliczona**: żadna miara nie jest gorsza o więcej niż rozrzut seedów planów. Natężenia dobowe bez zmian, czego należało się spodziewać, bo D24 przesuwa tylko godziny.

**Godziny** (`../przeglad/profil_a1d/`, `output/dzien/a1d_run/`):

| | C4b | a1d | TomTom / pomiar |
|---|---|---|---|
| indeks korytarzy o 8 h | 2,98 | 1,89 | 1,44 |
| indeks o 12 h | 1,12 | 1,10 | 1,34 |
| maks. indeksu po południu | 2,46 (18 h) | 2,18 (18 h) | 1,48 (16 h) |
| MAE indeksu 6–21 h względem TomTom | 0,41 | 0,27 | |
| udział nocy 22–6 w punktach SMH, mediana | 4,4% | 5,1% | 7,0% |

- Rano a1d prawie trafia w TomTom.
- Po południu szczyt jest za późny i za ostry. Przyczyna: powroty praca → dom z EMP (TV 0,31 wobec GBR Rys. 46, 19% o 18 h). Poprawia to a1f (D26).
- W południe nadal brakuje zatłoczenia. Poprawia to a1e (D25).
