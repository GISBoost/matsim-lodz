# L8: liczba pasów, geometria sieci i polskie wytyczne (2026-12-12)

Pytanie: czy błędy natężeń na motorway, trunk i primary wynikają ze złej liczby pasów lub geometrii w OSM i jakie natężenia dopuszczają polskie wytyczne.
Baza: N1 + tło z CV, 10%, średnia 2 seedów, mapa 2018 (przypięcie v2).

## Wnioski

1. **Liczba pasów jest dobra.** Model czyta ją z OSM poprawnie, a OSM zgadza się z ortofotomapą w obejrzanych miejscach.
2. **Błąd zależy od liczby pasów, nie od klasy drogi.** Ulice z jednym pasem na kierunek mają 0,71–0,72 pomiaru, z dwoma 0,93–0,95, z trzema 1,00–1,08 (dwie niezależne połowy przekrojów). SPSA stroił klasy, więc tego nie wychwycił.
3. **Geometria:** linki są cięciwami. Nie zmienia to długości ani czasu jazdy, ale utrudnia przypinanie pomiarów.
4. **Buspasy są liczone jako zwykłe pasy** (ok. 7,5 km primary: Kopcińskiego, Inflancka, Palki, Aleksandrowska).

![iloraz](pasy_iloraz.png)

**Jak czytać wykres.** Słupek = suma natężeń modelu / suma natężeń Mapy akustycznej 2018 na przekrojach o danej liczbie pasów na kierunek (1,0 = zgodność, < 1 model za mało). Lewy panel: kolor = klasa OSM, słupki z n < 20 pominięte. Prawy: te same dane w podziale na połowy FIT/TEST (bloki 2 km). Skrypt `wykres_pasy.py`.

## 1. Pasy: model kontra OSM (`audyt_pasow.py`)

| typ | km jezdni | z tagiem `lanes` | model = OSM (tam, gdzie jest tag) |
|---|---|---|---|
| motorway | 415,2 | 100% | 100% |
| trunk | 1,0 | 100% | 100% |
| primary | 393,8 | 90% | > 99% (różnica na 6 linkach, 0,4 km: `lanes=3`, `lanes:forward=2` dzielone po 1,5) |

- Primary bez tagu: 38,6 km, głównie dwukierunkowe, model przyjmuje 1 pas na kierunek.
- Pasy przeznaczone tylko do skrętu to 6,8% pasokilometrów primary w mieście. Są na krótkich wlotach; o przepustowości ciągu decyduje odcinek między skrzyżowaniami.

## 2. OSM kontra ortofotomapa (QGIS, Geoportal GUGiK)

![ortofoto](ortofoto.jpg)

**Jak czytać rysunek.** Kafel 120 × 90 m, czerwone linie = linki modelu (cięciwy między węzłami), żółte liczby = pasy w modelu. Jedna cięciwa = jedna jezdnia. Źródło: ortofotomapa GUGiK, WMS HighResolution.

| próba | zgodna liczba pasów |
|---|---|
| 24 miejsca na 12 ulicach o największym błędzie (`punkty.csv`, id 1–24) | 24 / 24; na Palki trzeci pas to buspas |
| 18 odcinków losowych motorway / trunk / primary (seed 4711) | 16 / 18; 2 nie do oceny (S14 na starszym zdjęciu, rondo) |

Ocena wzrokowa jednej osoby (agenta), bez pomiaru szerokości. InterSIT nie był potrzebny.

## 3. Geometria (`geometria.py`)

| klasa | km linków z cięciwą > 15 m od jezdni | maksimum |
|---|---|---|
| motorway | 59% | 382 m |
| primary | 9% | 149 m |
| secondary | 16% | 156 m |
| tertiary | 35% | 684 m |

- Długość linku pochodzi z prawdziwego przebiegu drogi, więc symulacja jest poprawna. Problem dotyczy map i przypinania pomiarów.
- Na 8 przekrojach primary dwie linie pomiaru miały w modelu jedną jezdnię (np. Włókniarzy: 13,8 wobec 43,4 tys.).
- Przypięcie do geometrii OSM z własną jezdnią dla każdej linii: %RMSE 42,3% zamiast 41,8%, suma 0,956 zamiast 0,941. **Wynik ogólny się nie zmienia**, poprawiają się pojedyncze miejsca.

## 4. Polskie wytyczne

**WR-D-23 (wersja 02, obowiązuje od 2026-07-13), tab. 5.2.1**, obszar aglomeracji, drogi ze skrzyżowaniami: górna granica natężenia dobowego przy zalecanych warunkach ruchu. Klasy przypisane jako ZAŁOŻENIE: primary = GP, secondary = G, tertiary = Z.

| klasa i przekrój | Qmax [tys./dobę] | pomiar 2018, średnia | model, średnia | przekroje z pomiarem > Qmax | z modelem > Qmax |
|---|---|---|---|---|---|
| A 2/2 (węzły) | 66 | 41,3 | 46,5 | 0% | 0% |
| GP 1/2 | 15 | 18,4 | 12,3 | 91% | 15% |
| GP 2/2 | 39 | 26,3 | 27,1 | 9% | 11% |
| GP 2/3 | 58 | 34,5 | 39,4 | 14% | 0% |
| G 1/2 | 11 | 16,9 | 11,6 | 82% | 54% |
| G 2/2 | 31 | 21,7 | 21,4 | 5% | 9% |
| G 2/3 | 45 | 33,8 | 31,2 | 29% | 19% |
| Z 1/2 | 7 | 9,6 | 6,9 | 60% | 47% |
| Z 2/2 | 21 | 15,0 | 11,9 | 18% | 4% |

- To granice planistyczne, a nie fizyczna przepustowość (WR-D-23 rozdz. 5.2 ust. 2), więc ulica może je przekraczać.
- Ulice 1/2 w Łodzi przenoszą według mapy 2018 więcej, niż zaleca wytyczna. Model trzyma je blisko granicy.
- **Pabianicka, Bartoszewskiego, Śmigłego-Rydza i Sikorskiego** mają w modelu 1,5–2,6× pomiaru, a mimo to mieszczą się w Qmax dla 2/3 (58 tys.). Liczba pasów ani przepustowość tego nie ograniczą; przyczyną jest wybór trasy albo popyt.

**GDDKiA 2019, tom II (projekt instrukcji), tab. 5.4:** przepustowość bazowa bez skrzyżowań, w pojazdach umownych na godzinę na pas: autostrady 2050–2250 (90–130 km/h), drogi S 2000–2150 (90–120), dwujezdniowe GP i G 1850–2000 (80–110). Model: motorway i trunk 2000, primary poza miastem 1500.
**GDDKiA 2025, zarządzenie nr 18 (jednojezdniowe zamiejskie):** 1380 poj./h na pas w bardzo dobrych warunkach. Model: 1500.

## 5. Obciążenie pasa w szczycie (`obciazenie_pasa.py`, połowa FIT, kierunki 50/50)

| pasy na kierunek | pomiar p50 / p95 [poj./h/pas] | model p50 / p95 | iloraz | %RMSE |
|---|---|---|---|---|
| 1 | 327 / 741 | 262 / 469 | 0,72 | 60,3 |
| 2 | 343 / 528 | 306 / 563 | 0,93 | 35,3 |
| 3 | 335 / 665 | 425 / 590 | 1,08 | 36,3 |

Na secondary z jednym pasem p95 pomiaru to 1 006 poj./h/pas, więcej niż 855 w modelu: tam przepustowość jest za niska.

## 6. Warianty sieci (`pipeline/net_lanes.py`, workflow `l8-pasy.yml`)

W obu odjęte buspasy (108 linków), plany i tło bez zmian, kontrola = N1+CV (2 seedy).

| wariant | przepustowość [poj./h/pas] | podstawa |
|---|---|---|
| A (liczba pasów) | 1 pas 1100, 2 pasy 812, 3 i więcej 778 | 855 × współczynniki wykorzystania pasów HCM 2000 (0,95 / 0,91); 1100 = ZAŁOŻENIE wsparte p95 pomiaru na połowie FIT |
| B (wytyczne) | primary 1110, secondary 925, tertiary 740 | 1850 (GDDKiA 2019) × 0,6 / 0,5 / 0,4 (WR-D-23); ZAŁOŻENIE: klasy i przeniesienie współczynników na przepustowość |

<!-- WYNIKI -->
