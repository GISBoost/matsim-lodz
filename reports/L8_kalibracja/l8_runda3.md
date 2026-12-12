# L8 runda 3 (2026-12-12): SPSA i Cadyts na GitHub Actions, poprawki walidacji

Run: [48880012560](https://github.com/GISBoost/matsim-lodz/actions/runs/48880012560) (`l8-night.yml`, mode=full, wszystkie zadania zielone, 0 stuck). 10% × 50 it., kontrola = baza N1 + tło z CV (runda 2, lokalnie, 2 seedy).

## Wnioski

1. **Baza zostaje bez zmian (N1 + tło z CV).** Ani SPSA, ani Cadyts nie poprawia niezależnych pomiarów ponad rozrzut seedów.
2. **Dwa błędy były w walidacji, nie w modelu** (ERRORS 9, 10). Po poprawce błąd bazy na mapie 2018 to 41,9% zamiast 49,7%, a na licznikach dopasowania 22,2% zamiast 26,9%.
3. **Mapa 2018 sama różni się od pomiarów o 26–38%** (niżej), więc dalsze strojenie parametrów pod nią grozi dopasowaniem do jej błędu.

## 1. Wyniki nocnego runu (stare przypięcie mapy 2018, wszystkie warianty liczone tak samo)

![warianty](runda3_gha.png)

**Jak czytać wykres.** Lewy panel: %RMSE (FHWA) natężeń dobowych wg zbioru pomiarów (słupek = run, niżej = lepiej); walidacja = punkty nieużyte w estymacji tła (D5). Prawy panel: suma modelu / suma pomiaru z Mapy akustycznej 2018 wg klasy OSM (1,0 = zgodność). Tabela: `runda3_gha.md`.

| %RMSE | N1+CV (s4711 / s1) | SPSA (s4711 / s1) | Cadyts (s4711) |
|---|---|---|---|
| walidacja GPR lekkie (n = 31) | 30,2 / 29,9 | 30,4 / 30,3 | 29,8 |
| walidacja SMH lekkie (n = 10) | 60,1 / 60,9 | 58,6 / 59,3 | 57,7 |
| walidacja ciężkie (n = 41) | 29,3 / 29,5 | 29,2 / 29,3 | 29,4 |
| SMH tab. 3 (n = 74) | 55,9 / 55,8 | 55,1 / 55,6 | 55,5 |
| liczniki dopasowania (n = 83, nie walidacja) | 26,4 / 27,3 | 28,3 / 28,1 | 22,3 |

Mapa 2018 po poprawce, 2 671 przekrojów o tych samych linkach w obu wersjach (artefakty GHA nie mają eventów, więc reszty nie da się przeliczyć):

| %RMSE / suma model : pomiar | N1+CV (s4711 / s1) | SPSA (s4711 / s1) | Cadyts |
|---|---|---|---|
| połowa FIT (cel SPSA, n = 1 482) | 44,8 / 44,5 | 42,8 / 44,0 | 45,3 |
| połowa TEST (n = 1 189) | 37,3 / 37,2 | 37,4 / 37,8 | 36,9 |
| primary | 1,05 / 1,06 | 0,98 / 0,96 | 1,06 |
| secondary | 0,90 / 0,90 | 0,93 / 0,95 | 0,89 |
| tertiary | 0,75 / 0,73 | 0,78 / 0,79 | 0,76 |

### SPSA (M2)

- Wynik: primary / secondary / tertiary = 814 / 1 044 / 1 074 poj./h/pas (start 855 / 855 / 760), 8 iteracji, 17 ewaluacji po 20 it. MATSim (`spsa/evals.csv`).
- Funkcja celu jest płaska: 49,6–51,9% we wszystkich ewaluacjach. Różnica w parze ± ma medianę 0,8 pp, a ten sam zestaw parametrów na dwóch seedach różni się o 1,4 pp. Gradient był więc w dużej części szumem.
- Cel liczono na przekrojach z błędem ERRORS 9.
- Tertiary rośnie o ok. 5 pp, ale TEST i GPR się nie poprawiają. Czas w opóźnieniu 6–9 h spada z 35,6% do 25,3%; bez pomiarów czasów przejazdu nie wiadomo, czy to lepiej.
- **Odrzucone.** Wartości HCM (D11) mają źródło i dają ten sam błąd.

### Cadyts (M3)

![korekty](cadyts_korekty.png)

**Jak czytać wykres.** Punkt = licznik użyty w Cadyts. Czerwony = Cadyts dopłaca za przejazd (model ma tam za mało pojazdów), niebieski = karze (za dużo). Duża korekta wskazuje miejsce, gdzie sieć, popyt albo przypięcie licznika nie zgadza się z pomiarem. Źródła: GPR 2025, SMH 2022. Skrypt `cadyts_korekty.py`, tabela `cadyts_korekty.csv`.

- Działa: korekty są niezerowe na 164 ze 165 linków, błąd liczników dopasowania spada z ok. 27 do 22%.
- Poprawa nie przenosi się na punkty niezależne: GPR −0,3 pp, TEST −0,4 pp; SMH −2,8 pp przy n = 10 i jednym seedzie nie rozstrzyga.
- **Nie wchodzi do bazy**, zostaje narzędziem diagnostycznym. Największe korekty: PD26 (+2,6), 91858 (+1,8), PD8 (−1,8), PD4 (−1,6), PD18 (+1,2), PD19 (−1,1).

## 2. Błędy walidacji

| błąd | skutek | poprawka |
|---|---|---|
| Mapa 2018 (`pomiary_lodz.py`): obserwacja sumowała wszystkie linie przecięte przekrojem 120 m, także ulice poprzeczne, a model brał najwyżej jeden link na kierunek | np. pomiar 84 tys./dobę na ulicy tertiary; 10% przekrojów dawało 63% sumy kwadratów błędu | obie strony liczą te same jezdnie: linie równoległe ± 30° i wszystkie linki równoległe ≤ 15 m od nich; przekrój bez pary odrzucony |
| Liczniki na wjazdach granicznych (`walidacja_lodz.py`): pojazdy zaczynające trasę na linku nie mają zdarzenia `entered link` | GPR 91824 (A2): jeden kierunek 50 zamiast 31,7 tys.; drugi taki licznik: 10056 | na linkach wjazdowych liczone też `vehicle enters traffic` |

Tolerancja 15 m (ZAŁOŻENIE) nie wpływa na wynik: dla 10 / 15 / 25 m baza ma 42,0 / 41,8 / 42,1%.

![po poprawce](runda3_v2.png)

**Jak czytać wykres.** Jak wyżej; szary i niebieski = L7, pomarańczowy i czerwony = obecna baza N1+CV, po dwa seedy. Tabela: `runda3_v2.md`, scatter: `runda3_v2_scatter.png` (model X, pomiar Y, OLS; mapa 2018 R² = 0,70, było 0,56).

| po poprawce | L7 (2 seedy) | N1+CV (2 seedy) |
|---|---|---|
| mapa 2018, %RMSE (n = 2 910) | 56,2 / 56,7 | 41,8 / 42,0 |
| primary / secondary / tertiary | 1,45 / 0,91 / 0,68 | 1,08 / 0,95 / 0,74 |
| liczniki dopasowania, %RMSE | 34,0 / 34,5 | 21,7 / 22,7 |

| screenline 2018, suma model − pomiar | L7 (s4711 / s1) | N1+CV (s4711 / s1) |
|---|---|---|
| kordon miasta | +21,6 / +22,3% | +3,6 / +3,3% |
| kordon centrum | +13,0 / +10,9% | −2,9 / −1,9% |
| przekrój N-S | +20,2 / +15,9% | +8,7 / +10,5% |
| przekrój E-W | +43,1 / +42,6% | +8,6 / +12,2% |

Wniosek z rundy 2 (N1 + CV lepsze od L7) zostaje i jest mocniejszy. Liczb mapy 2018 i screenlines sprzed tej poprawki nie porównujemy z nowymi.

## 3. Ile błędu jest w samych danych

W 23 miejscach, gdzie na tych samych linkach jest pomiar (GPR 2025 albo SMH 2022) i wartość mapy 2018:
- mapa 2018 względem pomiaru: %RMSE 38,4%, bez PD4 (27 wobec 58 tys.) 26,1%, mediana błędu bezwzględnego 15%;
- model względem tych samych pomiarów: 36,7%.

Próba jest mała, a lata pomiarów różne, więc to rząd wielkości, a nie próg.

## 4. Co zostaje do wyjaśnienia

- **Tertiary 0,74** i przekroje 10–20 tys./dobę (0,84) zaniżone, a poniżej 5 tys. zawyżone (1,67).
- **Przypięcie liczników SMH.** PD18 ma jeden kierunek. PD26: pomiar 26,6 tys., mapa 2018 13 tys., model 10 tys. PD4: pomiar 27 tys., mapa 58 tys., model 40 tys. PD24: pomiar 2,7 tys., model 12,5 tys. PD17: pomiar 24 tys., mapa 29 tys., model 44 tys. Liczniki SMH dopasowania (PD4, PD18, PD26) wchodzą do estymacji tła, więc zły link psuje macierz.
- SMH tab. 3 używa tej samej reguły „jeden link na kierunek” i mediany po wszystkich fragmentach ulicy (0,50), definicja do sprawdzenia.

## Czego nie sprawdzono

- Cadyts na drugim seedzie; SPSA na poprawionym celu (nieopłacalne przy tym szumie).
- Przypięcia w QGIS: screenlines, PD4, PD17, PD18, PD24, PD26.
