# a1e: godziny wyjść dom → inne cele wg GBR (D25)

Rozszerzenie D24 o godziny wyjazdu dom → cele inne niż praca i szkoła (5 klas: < 8, 8–11, 11–13, 13–16, ≥ 16 h). Powód: dziura 11–13 h w planach z EMP i puste korytarze w południe ([przegląd](../przeglad/przeglad_2026-12-15.md#popyt-w-ciągu-dnia-i-sygnalizacja-2026-12-16)). Tło jak w planach a1d przed kalibracją (lekkie C4, ciężkie C4b).

![plany a1e](a1_walidacja.png)

**Jak czytać wykres:** opis jest w stopce PNG. Niebieskie słupki to dane (GUS, GBR, SIO), pomarańczowe to plany.

| plany | a1d | a1e |
|---|---|---|
| TV godzin dom → praca / dom → inne | 0,053 / 0,224 | 0,051 / 0,107 |
| mediana wyjazdu dom → inne [h] | 11,55 | 10,38 |
| ruchliwość / bez podróży | 1,960 / 22,7% | 1,960 / 22,7% |
| maks. błąd par (dom → szkoła) | 1,14 pp | 1,51 pp |
| raking: neff / maks. błąd / zbieżność | 373 / 2,0% / tak | 340 / 2,0% / tak |

Test lokalny 2 iteracji (zimny start, stałe C3 berlin7): rc 0, 20 utkniętych nóg (a1d: 32), auto 28% (oczekiwane przy zimnym starcie, ERRORS 29).

## Stałe trybów (run 49901232356, 2026-12-17)

8 rund, stałe po rundzie 8: car 1,548, ride −3,627, pt 0,139, bike −1,727 (`asc/`). Przebiegi potwierdzające: auto 46,6 / 46,2%, pt 19,9 / 20,1%, walk 15,7 / 15,9%, ride 11,8 / 12,0%, bike 5,9 / 5,8%, wszystko w ±1 pp S2.

## Tło i run

- Lekkie `a1e_lcv`: 413,6 tys. podróży/dobę, τ = 15, 3 iteracje.
- `od_warnings`: brak flag (S1 4,13).
- Plany `plans_a1e_bg_10pct`. Test 2 iteracji: rc 0, 3 utknięte nogi, auto 42% (ciepły start).
- Run `a5.yml` [50024262831](https://github.com/GISBoost/matsim-lodz/actions/runs/50024262831), 50 it., seedy 4711 i 1.

## Wyniki runu 50024262831 (2026-12-17)

Udziały mieszkańców (seed 4711 / 1): auto 46,7 / 46,2%, pt 19,9 / 20,1%, walk 15,7 / 15,9%, ride 11,9 / 12,0%, bike 5,8 / 5,9%, w ±1 pp S2. Walidacja z autobusami: `walidacja/`.

| %RMSE (FHWA) | C4b | a1d | a1e | rozrzut planów |
|---|---|---|---|---|
| lekkie GPR dopasowanie / walidacja | 25,3 / 29,9 | 25,1 / 29,9 | 25,3 / 30,2 | 0,3 pp |
| lekkie SMH dopasowanie / walidacja | 34,0 / 43,1 | 34,7 / 44,0 | 35,2 / 43,4 | 1,4 pp |
| ciężkie razem / SMH (walidacja) | 30,0 / 47,2 | 30,5 / 48,6 | 29,8 / 50,6 | 8,4 pp (SMH) |
| mapa 2018: %RMSE | 41,5 | 41,7 | 41,6 | |

**Bramka D23 zaliczona**: lekkie GPR walidacja +0,3 pp względem C4b, czyli dokładnie na granicy rozrzutu planów; reszta wyraźnie w rozrzucie.

**Godziny** (`../przeglad/profil_a1e/`, `output/dzien/a1e_run/`, `../przeglad/godziny_gbr/`):

| | C4b | a1d | a1e | TomTom / pomiar |
|---|---|---|---|---|
| indeks korytarzy o 8 h | 2,98 | 1,89 | 2,39 | 1,44 |
| indeks o 12 h (model bez sygnalizacji) | 1,20 | 1,10 | 1,15 | 1,34 |
| maks. indeksu po południu | 2,46 (18 h) | 2,18 (18 h) | 1,62 (17 h) | 1,48 (16 h) |
| MAE indeksu 6–21 h | 0,41 | 0,27 | **0,22** | |
| MAE 6–9 / 10–14 / 15–19 h | 0,61 / 0,20 / 0,61 | 0,26 / 0,25 / 0,40 | 0,37 / 0,19 / 0,21 | |
| udział nocy 22–6 w punktach SMH, mediana | 4,4% | 5,1% | 5,0% | 7,0% |
| wszystkie podróże mieszkańców: TV wobec GBR Rys. 43 | 0,153 | 0,127 | 0,138 | |
| podróże 10–14 h | 24,0% | 23,4% | 26,5% | 18,9% |

- Południe prawie się nie poprawiło: indeks o 12 h 1,15 (a1d 1,10, TomTom 1,34), MAE 10–14 h 0,19 wobec 0,25, choć wyjazdy dom → inne mają teraz kształt GBR (TV 0,11). Potwierdza to ERRORS 30: deficytu w południe nie tłumaczą godziny podróży mieszkańców.
- Rano gorzej niż a1d (8 h: 2,39 wobec 1,89). Raking przesuwa część wyjść dom → inne na 7–9 h (GBR: 20% tych wyjść), co dokłada się do szczytu pracy.
- Po południu wyraźnie lepiej (maks. 1,62 wobec 2,18): mniej wyjść dom → inne po 15 h.
- Łączna MAE indeksu najlepsza z dotychczasowych (0,22), ale zysk pochodzi z popołudnia, a koszt jest rano. Rozkład wszystkich podróży wobec GBR jest gorszy niż w a1d (TV 0,138 wobec 0,127).
- Wniosek: D25 sam nie jest wart przyjęcia; a1f (D25 + D26) sprawdzi, czy poprawa powrotów praca → dom daje to samo popołudnie bez kosztu rano.

