# Łódź wobec TomTom: czasy przejazdu, profil godzinowy, prędkości swobodne (2026-12-16)

Plan: [plan_tomtom.md](../../docs/projekt/plan_tomtom.md). Skrypt `pipeline/tomtom_lodz.py` (`sample`, `model`, `selftest`, `fetch`, `chart`). Wariant A jak w Kutnie (D22 Kutna): odpowiedzi TomTom tylko w pamięci procesu, w repo same agregaty, grupy poniżej 5 obiektów ukryte. Model: C4b (2 seedy MATSim) i baza N1 (tylko auto), czasy linków z eventów, najkrótsze trasy po czasie w danej godzinie. TomTom: typowy czas dla wtorku 12.01.2027 (`departAt` w przyszłości) i `noTrafficTravelTimeInSeconds`.

Zapytania: 409 z budżetu 800 (6 testowych + 403), 398 × HTTP 200, 11 × HTTP 400 (segmenty Flow na ulicach lokalnych bez danych TomTom). Log bez klucza i bez odpowiedzi: `fetch_tomtom.tsv`.

## T0: zatłoczenie całego miasta (bez zapytań)

| | doba | 7–9 h | 15–18 h | 0–5 h |
|---|---|---|---|---|
| model C4b, dodatkowy czas wobec swobodnego | 65% | 128% | 49% | 1% |
| model N1 | 62% | 116% | 64% | 1% |
| TomTom Traffic Index 2025, Łódź | 72,8% (średnia roczna, wszystkie dni) | | | |

Rząd wielkości się zgadza. Definicje różnią się (model: dzień roboczy, ważenie przejazdami linków; TomTom: rok i własny czas swobodny), więc tej liczby nie dopasowujemy. Szczegóły: `t0_congestion.json`.

## Czasy tras: 45 par z podróży mieszkańców autem (3–12 km w linii prostej)

Iloraz = mediana czasu modelu / TomTom. TAG = udział tras w 15% albo 60 s (TAG M3.1 wymaga > 85%).

| model, zestaw | swobodny | 07:30 | 12:30 | 16:00 | długość trasy |
|---|---|---|---|---|---|
| C4b analiza (n = 30) | 0,92 · TAG 57% | 1,04 · TAG 50% | **0,77** · TAG 20% | 0,84 · TAG 37% | 0,98 |
| C4b walidacja (n = 15) | 0,90 · TAG 60% | 1,07 · TAG 40% | **0,73** · TAG 20% | 0,74 · TAG 47% | 0,98 |
| N1 analiza | 0,92 | 1,16 | 0,74 | 0,98 | 0,98 |
| N1 walidacja | 0,90 | 1,21 | 0,72 | 0,84 | 0,98 |

%RMSE (FHWA) C4b: swobodny 16–20%, rano 22–23%, południe 27–32%, popołudnie 25–28% (`metrics.json`).

## Profil godzinowy: 8 korytarzy do centrum

![TomTom](tomtom.png)

**Jak czytać wykres:**
- **Lewy panel:** profil godzinowy 8 korytarzy do centrum. Każda linia to mediana z korytarzy ilorazu czasu przejazdu do najkrótszego czasu w ciągu dnia.
  - Pomarańczowa: TomTom, typowy wtorek.
  - Niebieska: model C4b.
  - Szara: baza N1.
  - Zielona: spowolnienie autobusów ZDiT z GTFS-RT, względem 20–21 h.
- **Prawy panel:** iloraz prędkości swobodnej modelu do `freeFlowSpeed` TomTom w grupach `f_g`.
  - Wąsy to 95% przedział bootstrap.
  - Grupy z mniej niż 5 segmentami są ukryte (warunki licencji).

## Prędkości swobodne segmentów (`f_g` z Kutna, D7)

Segmenty przyjęte, gdy odcinek TomTom przechodzi ≤ 20 m od środka linku i jest równoległy (30°): 81 ze 140.

| grupa | n analiza / walidacja | model / TomTom | TomTom / limit | model / limit (`f_g`) |
|---|---|---|---|---|
| E główne w mieście | 38 / 19 | 0,85 (0,80–0,96) / 1,04 (0,85–1,14) | 1,00 / 0,81 | 0,85 |
| F lokalne w mieście | 10 / ukryte | 0,63 (0,57–1,02) | 0,87 | 0,55 |
| B drogi poza miastem | 7 / ukryte | 1,08 (0,74–1,19) | 0,92 | 1,00 |
| A autostrady | ukryte | | | |

## Wnioski

1. **Najwyraźniejszy błąd to brak zatłoczenia w ciągu dnia.** TomTom ma plateau +33–40% od 7 do 17 h. Model wraca do +8–14% między 10 a 14 h. Czasy w południe są o 23–27% za krótkie (oba zestawy, obie wersje modelu). To samo pokazują autobusy RT (południe 1,06–1,09, model 1,01) i SMH (za duży udział ruchu 6–18 w szczytach, przegląd 2026-12-16). Prędkości tego nie tłumaczą: w nocy model jest tylko 8–10% szybszy. Przyczyna leży raczej w popycie poza szczytami (wyjścia w ciągu dnia, ruch służbowy i dostawczy) albo w braku opóźnień na skrzyżowaniach z sygnalizacją, które TomTom mierzy, a QSim nie.
2. **Szczyt poranny modelu C4b jest za ostry i za późny:** 1,86 o 8 h wobec 1,42–1,44 o 7–8 h. Ten problem adresuje D24 (godziny wyjazdu wg GBR, łańcuch a1d). Rano w średniej trasie model jest zgodny (1,04–1,07).
3. **Prędkości swobodne:** `f_E` 0,85 mieści się w rozrzucie (analiza 0,85, walidacja 1,04 względem TomTom). `f_F` 0,55 jest wyraźnie poniżej `freeFlowSpeed` TomTom (0,87 limitu), ale n = 10 i TomTom nie ma danych dla większości ulic lokalnych. W całej trasie model jest i tak o 8–10% szybszy niż czas swobodny TomTom, bo nie ma opóźnień na węzłach. **Podniesienie `f_F` skróciłoby czasy jeszcze bardziej, więc go nie proponuję.**
4. **`f_g` bez zmian (T4).** Zmiana prędkości nie poprawi błędu w południe i pogorszy zgodność rano. Do decyzji użytkownika zostaje osobny krok: opóźnienia skrzyżowań z sygnalizacją (G1 w Kutnie) albo popyt w ciągu dnia.
5. **Ponowne sprawdzenie po a1d:** pary i korytarze to 263 zapytania; zostało 391 z budżetu 800.

## Ograniczenia

- Typowy czas TomTom to profil dostawcy, nie pomiar.
- Model to próbka 10% (przepustowość skalowana), 2 seedy MATSim. Trasy modelu to najkrótsze ścieżki po średnich czasach linków, a nie trasy agentów.
- Korytarze to tylko 8 tras do centrum; różnice poniżej około 5% nie są wynikiem.
- Odpowiedzi nie są zapisane, więc nowa metryka wymaga nowych zapytań.
