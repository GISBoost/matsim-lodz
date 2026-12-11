# L8 runda 2 (2026-12-11): D11 (sieć N1) i D12 (tło z CV), kroki 0–3

Liczby z runów 10% × 50 it. (`config_10pct.xml`, `-Xmx9g`), walidacja dokładnie jak `walidacja_base10` (`waliduj_run.sh`: `walidacja_lodz.py`, `diag_klasy.py`, `queues.py` 6–9 h, `check_events.py`). Decyzje zakresu należą do Ciebie; poniżej liczby i warunek zmiany bazy z zadania.

## Tabela wyników

![porównanie](l8_runda2.png)

**Jak czytać wykres.** Lewy panel: %RMSE (FHWA) natężeń dobowych wg zbioru pomiarów (słupek = wariant, niżej = lepiej); walidacja = punkty nieużyte w estymacji tła (D5). Prawy panel: suma modelu / suma pomiaru z Mapy akustycznej 2018 wg klasy OSM linku (1,0 = zgodność). Skrypt `porownanie.py`, tabela `l8_runda2.md`/`.json`.

| zbiór | n | L7 s4711 | L7 s1 | N0+CV s4711 | N1+CV s4711 | N1+CV s1 |
|---|---|---|---|---|---|---|
| walidacja GPR lekkie, %RMSE / mediana | 31 | 34,4 / 1,06 | 34,6 / 1,07 | 29,2 / 0,95 | 30,2 / 0,93 | 29,9 / 0,94 |
| walidacja SMH lekkie | 10 | 78,1 / 1,01 | 80,3 / 1,02 | 73,2 / 0,92 | 60,1 / 0,88 | 60,9 / 0,88 |
| walidacja ciężkie | 41 | 33,9 / 0,88 | 34,0 / 0,86 | 30,0 / 0,83 | 29,3 / 0,80 | 29,5 / 0,84 |
| dopasowanie lekkie (nie walidacja) | 83 | 37,1 / 0,94 | 37,6 / 0,94 | 37,5 / 0,91 | 26,4 / 0,91 | 27,3 / 0,91 |
| SMH tab. 3 | 74 | 57,6 / 0,46 | 57,9 / 0,46 | 58,2 / 0,42 | 55,9 / 0,50 | 55,8 / 0,48 |
| mapa 2018 | 3 030 | 58,0 / 0,84 | 58,9 / 0,83 | 56,3 / 0,77 | 49,9 / 0,81 | 49,4 / 0,81 |
| iloraz primary (suma model / pomiar 2018) | | 1,32 | 1,33 | 1,28 | 0,97 | 0,98 |
| iloraz secondary | | 0,83 | 0,81 | 0,79 | 0,85 | 0,86 |
| iloraz tertiary | | 0,63 | 0,64 | 0,58 | 0,70 | 0,69 |
| PD17 model / pomiar (SMH) | | 2,17 | 2,23 | 2,08 | 1,78 | 1,81 |
| czas jazdy w opóźnieniu 6–9 h | | 37,8% | 37,9% | 35,6% | 35,7% | 35,4% |
| stuck | | 0 | 0 | 0 | 0 | 0 |
| nogi car (eventy = plany) | | 112 398 | 112 398 | 110 867 | 110 867 | 110 855 |

Plany L8: tło lekkie 44 524 (N0) / 44 536 (N1) agentów, ciężkie 6 535; agenci bez tła 20 538. Nogi car różnią się od L7 (112 398) o ok. 1,4%, bo macierze tła są inne.

## Rozrzut seedów (10%)

| zbiór | L7: s4711 − s1 [pp] | N1+CV: s4711 − s1 [pp] |
|---|---|---|
| walidacja GPR lekkie | −0,2 | +0,3 |
| walidacja SMH lekkie | −2,2 | −0,8 |
| walidacja ciężkie | −0,1 | −0,2 |
| tab. 3 | −0,3 | +0,1 |
| mapa 2018 | −0,9 | +0,5 |
| ilorazy klas | ≤ 0,02 | ≤ 0,01 |

Rozrzut seedów MATSim to ok. 0,1–1 pp (SMH, n = 10: do 2,2 pp). Zmiana średnich L7 → N1+CV (2 seedy): GPR −4,5, SMH −18,7, ciężkie −4,6, tab. 3 −1,9, mapa 2018 −8,8 pp, więc wszystkie większe niż rozrzut seedów (tab. 3 najmniej: 1,9 vs 0,3).

## Rozdzielenie D11 i D12 (seed 4711, wartości względem L7 s4711)

| zbiór | L7 | N0+CV (tylko D12) | N1+CV (D11+D12) |
|---|---|---|---|
| walidacja GPR | 34,4 | 29,2 (−5,2) | 30,2 (−4,2) |
| walidacja SMH | 78,1 | 73,2 (−4,9) | 60,1 (−18,0) |
| walidacja ciężkie | 33,9 | 30,0 (−3,9) | 29,3 (−4,6) |
| mapa 2018 | 58,0 | 56,3 (−1,7) | 49,9 (−8,1) |
| primary / secondary / tertiary | 1,32 / 0,83 / 0,63 | 1,28 / 0,79 / 0,58 | 0,97 / 0,85 / 0,70 |

- D12 sam poprawia natężenia walidacji GPR i ciężkich (−4 do −5 pp), ale nie ilorazy klas (tertiary 0,58 gorzej).
- D11 sam (N1 wobec N0 przy tym samym tle) poprawia SMH (−13 pp), mapę 2018 (−6,4 pp) i ilorazy klas; na walidacji GPR jest o +1,0 pp gorzej niż N0 (w granicach rozrzutu seedów 0,3).
- Poprawa ilorazów klas pochodzi z D11. Wariantu D11 z tłem L6f (rozdzielenie w drugą stronę) nie liczono.

## Krok 1: runy bez tła N0 / N1, iteracja 50 (`diag_n0_n1_it50.json`, sami agenci / pomiar 2018)

| klasa | n | N0 | N1 | N1 / N0 |
|---|---|---|---|---|
| primary | 646 | 0,987 | 0,793 | 0,804 |
| secondary | 864 | 0,700 | 0,732 | 1,046 |
| tertiary | 1 368 | 0,469 | 0,548 | 1,168 |

Wyniki jak w it. 30 (0,98/0,79; 0,71/0,74; 0,48/0,55). 0 stuck, 59 796 nóg car w obu runach.

## Krok 2: estymacja tła z CV (`prior=all cv=5 taus=15,30,60 iters=150`, 83 liczniki dopasowania; `k2_od_l8_*.json/png`)

| wariant | wybrane τ [min] | iteracje | CV %RMSE it. 0 → minimum | alpha_grup (tranzyt / granica / gmina_LOM / Łódź heks–heks) | podróże/dobę (100%) |
|---|---|---|---|---|---|
| N0 lcv | 15 | 7 | 60,5 → 56,3 | 943,6 / 55,8 / 143,1 / 0 | 445 235 |
| N1 lcv | 15 | 7 | 53,1 → 47,7 | 966,2 / 51,0 / 143,2 / 0 | 445 359 |
| N0 heavy | 60 | 1 | 40,4 → 37,1 | 155,3 / 0 / 7,3 / 12,5 | 65 346 |
| N1 heavy | 60 | 1 | 40,4 → 37,1 | identyczne jak N0 (ciężkich nie ma w runach bez tła) | 65 346 |

Pozostałe τ (lcv N0): 30 → 58,7, 60 → 60,3. Skala „Łódź heks–heks” lekkich = 0 także na N1 (ruch w mieście wypełniają agenci). Wobec L7 (D9): lekkie 443 665, ciężkie 82 355 podróży/dobę.
Nie uruchamiałem osobnego `od_warnings` (kontrola S1–S3) po tej estymacji: nie sprawdzone.

## Warunki zmiany bazy (zadanie)

1. Średnia 2 seedów N1+CV nie pogarsza walidacji niezależnej ponad rozrzut seedów L7: spełnione (GPR 30,1 vs 34,5; SMH 60,5 vs 79,2; ciężkie 29,4 vs 34,0).
2. Poprawia ilorazy klas: spełnione (primary 1,32 → 0,97, secondary 0,83 → 0,85, tertiary 0,63 → 0,70).

**Baza zmieniona na N1 + nowe tło.** `scenarios/lodz/network.xml.gz` = N1 (L7 zostaje w `network_l7.xml.gz`), klucze `capacity_lane` odkomentowane w `config/network.properties`, `config_10pct.xml` czyta `plans_l8_N1_10pct.xml.gz`. `config_1pct.xml` zostaje na planach L7 1% (z siecią N1, więc przepustowości różnią się od raportu L7). Smoke po zmianie: 0 stuck, 20 nóg car.

## Wniosek liczbowy i pozostałe odchylenia

- primary 0,97 (było 1,32), tertiary nadal 0,70 (< 0,7 próg kroku 4 planu: leży na granicy), PD17 nadal 1,8× pomiaru, tab. 3 mediana 0,50.
- Opóźnienie 6–9 h praktycznie bez zmian (38% → 36%).

## Czego nie sprawdzono

- Kroki 4–7 planu (popyt lokalny, freespeed 0,71, Cadyts, 25%): nie robione, następne w kolejce.
- Wariant N1 + tło L6f (rozdzielenie w drugą stronę), więcej niż 2 seedy.
- `od_warnings` po nowych macierzach; top-10 celów i test 2 it. nie powtarzane (config bez zmian poza plikami wejściowymi, cele pracy ten sam generator co L7).
- Walidacja nie jest w pełni niezależna dla SMH lekkie (n = 10). Punkty mapy 2018 i tab. 3 nie były użyte w estymacji.
- Sprawdzenie w QGIS: PD17, PD18, PD26, przekroje > 1000 poj./h/pas na tertiary (z l8.md).
- Wpływ zmiany N1 na `plans.py` i `background_od.py` (czytają `network.xml.gz`): trasy swobodne zależą od długości i prędkości, te same w N0 i N1, więc bez wpływu; nie testowane regeneracją L7.
