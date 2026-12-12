# L8: liczba pasów, geometria sieci i polskie wytyczne (2026-12-12)

Pytanie: czy błędy natężeń na motorway, trunk i primary wynikają ze złej liczby pasów lub geometrii w OSM i jakie natężenia dopuszczają polskie wytyczne.
Baza: N1 + tło z CV, 10%, średnia 2 seedów, mapa 2018 (przypięcie v2).

## Wnioski

1. **Liczba pasów jest dobra.** Model czyta ją z OSM poprawnie, a OSM zgadza się z ortofotomapą w obejrzanych miejscach.
2. **Błąd zależy bardziej od liczby pasów niż od klasy drogi** (także po użyciu klas urzędowych z BDOT10k, §4). Ulice z jednym pasem na kierunek mają 0,71–0,72 pomiaru, z dwoma 0,93–0,95, z trzema 1,00–1,08 (dwie niezależne połowy przekrojów). SPSA stroił klasy, więc tego nie wychwycił.
3. **Geometria:** linki są cięciwami. Nie zmienia to długości ani czasu jazdy, ale utrudnia przypinanie pomiarów.
4. **Klasy OSM nie odpowiadają polskim klasom dróg.** W Łodzi tylko 46% długości `primary` to GP, 51% to G. Klasę bierzemy z BDOT10k (§4), a wariant B (§6) był policzony na błędnym założeniu.
5. **Buspasy są liczone jako zwykłe pasy** (ok. 7,5 km primary: Kopcińskiego, Inflancka, Palki, Aleksandrowska).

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

### Klasa drogi: BDOT10k zamiast klasy OSM (`bdot_klasy.py`)

Źródło: `OT_SKJZ_L`, pole `KLASADROGI` (5 powiatów ŁOM, paczki z 2025–2026). Dopasowanie do linków: punkt co 20 m na geometrii OSM, najbliższa jezdnia BDOT do 15 m i 30°, pierwszeństwo ma zgodna nazwa ulicy.

![klasy](bdot_klasy.png)

**Jak czytać wykres.** Po lewej jeden pasek = jedna klasa OSM, kolory = klasa urzędowa z BDOT10k (udział w długości linków w Łodzi, kierunki liczone osobno). Po prawej słupek = suma natężeń modelu / suma pomiarów 2018 na przekrojach danej klasy urzędowej i liczby pasów (1,0 = zgodność), n = liczba przekrojów. Skrypt `wykres_bdot.py`.

| OSM w Łodzi | km | GP | G | Z | L | inne |
|---|---|---|---|---|---|---|
| primary | 128 | **46%** | **51%** | 2% | 0% | 0% |
| secondary | 185 | 12% | **45%** | **40%** | 0% | 2% |
| tertiary | 628 | 2% | 1% | **74%** | 19% | 5% |

- **Założenie „primary = GP, secondary = G, tertiary = Z” jest błędne** dla około połowy primary i secondary. `primary` w klasie G: Bartoszewskiego, Jana Pawła II, Aleksandrowska, Brzezińska, Inflancka i część Włókniarzy. `secondary` w klasie GP: Rokicińska, Rzgowska, Bandurskiego.
- Kontrola: bez użycia nazwy przy wyborze jezdni nazwa ulicy zgadza się na 97,5% długości. Na 5% długości linków jedna klasa ma < 80% punktów (końce ulic, węzły).
- Ograniczenia: poza 5 powiatami (bufor sieci) klasy z BDOT nie ma. 4,4 km secondary i 0,9 km Pabianickiej (`primary_link`) dostaje klasę „wewnętrzna”: do wyjaśnienia przed użyciem w sieci. BDOT nie ma liczby pasów (`LICZBAJEZDNIDROGI` puste), ma szerokość nawierzchni.
- **Szerokość BDOT a pasy OSM:** mediana na pas 3,5 m na primary z trzema pasami i 3,5 m na secondary dwukierunkowych 1 + 1. **Błąd OSM:** drogi dwukierunkowe z `lanes=1` model liczy jako 0,5 pasa na kierunek (400 poj./h). Wszystkie drogi klasy G z tym tagiem (7,5 km secondary poza Łodzią: DW715 Główna, DW716 Piotrkowska) mają w BDOT 5,5–6,3 m, a na ortofoto linię środkową, czyli po pasie na kierunek (na 2 odcinkach DW715 linii nie widać przez cień drzew). Węższe tertiary (4–5 m, bez linii) zostają bez zmian. Na Bartoszewskiego linki 1-pasowe to jezdnie zbiorcze i łącznice (ortofoto), więc OSM jest dobre.

### Wartości graniczne

**WR-D-23 (wersja 02, obowiązuje od 2026-07-13), tab. 5.2.1**, obszar aglomeracji, drogi ze skrzyżowaniami (A: węzły), górna granica natężenia dobowego przy zalecanych warunkach ruchu, klasa z BDOT10k:

| klasa i przekrój | n | Qmax [tys./dobę] | pomiar 2018, średnia | model, średnia | model / pomiar | pomiar > Qmax | model > Qmax |
|---|---|---|---|---|---|---|---|
| A 2/2 | 42 | 66 | 41,3 | 46,5 | 1,13 | 0% | 0% |
| A 2/3 | 9 | 104 | 47,4 | 54,6 | 1,15 | 0% | 0% |
| G 1/2 | 68 | 11 | 18,4 | 12,8 | 0,70 | 91% | 76% |
| G 2/2 | 171 | 31 | 24,3 | 25,2 | 1,04 | 9% | 15% |
| G 2/3 | 254 | 45 | 35,4 | 36,3 | 1,03 | 28% | 34% |
| G 2/4 | 51 | 62 | 47,8 | 42,9 | 0,90 | 0% | 0% |
| GP 1/2 | 12 | 15 | 21,3 | 10,9 | 0,51 | 100% | 0% |
| GP 2/2 | 118 | 39 | 21,7 | 22,9 | 1,06 | 1% | 8% |
| GP 2/3 | 231 | 58 | 34,6 | 38,2 | 1,10 | 3% | 0% |
| GP 2/4 | 43 | 78 | 28,4 | 35,7 | 1,26 | 0% | 0% |
| Z 1/2 | 691 | 7 | 10,9 | 7,7 | 0,70 | 68% | 54% |
| Z 2/2 | 298 | 21 | 17,2 | 14,0 | 0,81 | 29% | 10% |
| Z 2/3 | 75 | 32 | 21,1 | 19,1 | 0,91 | 13% | 9% |

- To granice planistyczne, a nie fizyczna przepustowość (WR-D-23 rozdz. 5.2 ust. 2), więc ulica może je przekraczać.
- Ulice 1/2 w Łodzi przenoszą według mapy 2018 więcej, niż zaleca wytyczna. Model trzyma je blisko granicy.
- **Pabianicka, Bartoszewskiego, Śmigłego-Rydza i Sikorskiego** mają w modelu 1,5–2,6× pomiaru, a mimo to mieszczą się w Qmax dla 2/3 (58 tys. dla GP: Pabianicka, Śmigłego-Rydza; 45 tys. dla G: Bartoszewskiego, Sikorskiego; Pabianicka i Bartoszewskiego blisko granicy). Liczba pasów ani przepustowość tego nie ograniczą; przyczyną jest wybór trasy albo popyt.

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

**Wariant B ma błędne klasy** (primary = GP itd., §4). Dlatego powstał B2.

| wariant | różnica wobec B |
|---|---|
| B2 (klasy BDOT10k) | te same wartości 1110 / 925 / 740 dla klas GP / G / Z z BDOT10k; inna klasa albo jej brak = jak w B (ZAŁOŻENIE). Zmiana na 2 709 linkach. Dodatkowo 85 linków z `lanes=1` i szerokością BDOT ≥ 5,5 m (2 × 2,75 m, ZAŁOŻENIE) dostaje 1 pas na kierunek (ok. 14 km dróg) |

## 7. Wyniki wariantów (10% × 50 it., seedy 4711 i 1, 0 stuck)

Runy GHA 48957661727 (A, B) i 48960936414 (B2). W tabeli wartości dla obu seedów: s4711 / s1. Pełne tabele: [wyniki_walidacja.md](wyniki_walidacja.md) i `wyniki.csv` (`wyniki.py`).

| miara | N1 (baza) | A (liczba pasów) | B (klasa OSM) | B2 (klasa BDOT) |
|---|---|---|---|---|
| mapa 2018, połowa TEST, %RMSE | 36,9 / 38,0 | **36,8 / 36,5** | 39,9 / 40,2 | 39,7 / 40,1 |
| mapa 2018, całość v2, %RMSE | 41,8 / 42,0 | **40,7 / 40,3** | 45,4 / 45,6 | 44,1 / 45,0 |
| GPR, walidacja, lekkie (n = 31), %RMSE | 30,2 / 29,9 | 30,3 / 30,2 | 29,8 / 29,7 | 29,6 / 29,6 |
| SMH, walidacja, lekkie (n = 10), %RMSE | 54,0 / 55,2 | **48,5 / 48,9** | 60,1 / 60,3 | 62,8 / 62,9 |
| liczniki dopasowania (n = 83), %RMSE | **22,5 / 23,5** | 25,0 / 24,4 | 28,7 / 29,4 | 26,7 / 26,3 |
| screenlines, średni błąd bezwzględny, % | 5,9 / 7,0 | **4,6 / 5,1** | 12,9 / 13,1 | 9,4 / 9,4 |
| kordon centrum, model − pomiar, % | **−2,9 / −1,9** | −7,5 / −7,0 | 4,0 / 4,0 | 1,2 / −0,6 |
| 1 pas na kierunek (TEST), model / pomiar | 0,71 / 0,70 | **0,78 / 0,78** | 0,68 / 0,67 | 0,67 / 0,67 |
| 3 pasy (TEST), model / pomiar | **1,00 / 1,01** | 0,91 / 0,92 | 1,05 / 1,05 | 1,03 / 1,03 |
| 4 ulice zawyżone, model / pomiar | 1,62 / 1,62 | **1,49 / 1,48** | 1,78 / 1,77 | 1,74 / 1,77 |

![wyniki](wyniki.png)

**Jak czytać wykres.** Słupek = średnia z 2 seedów, białe kropki = poszczególne seedy. Po lewej iloraz sum model / pomiar (1,0 = zgodność), po prawej %RMSE (mniej = lepiej). TEST = połowa przekrojów 2018 nieużyta do doboru wartości. Źródło: Mapa akustyczna 2018.

- **B i B2 odpadają.** Prawdziwe klasy z BDOT poprawiają B (screenlines 13,0 → 9,4%, liczniki dopasowania 29,1 → 26,5%), ale oba warianty są gorsze od N1. Współczynniki 0,6 / 0,5 / 0,4 z WR-D-23 dotyczą granic planistycznych; użyte jako przepustowość dają za dużo na ulicach GP i G z 2–3 pasami i za mało na jednopasowych Z.
- **A jest lepszy od N1 na mapie 2018, SMH i screenlines**, ponad rozrzut 2 seedów, ale na połowie TEST tylko o ok. 1 pp. GPR bez zmian.
- **Koszt A:** kordon centrum −7% zamiast −2,4%, gorsze liczniki dopasowania, suma ruchu na przekrojach 0,92–0,93 zamiast 0,95–0,96. Tło było estymowane na sieci N1, więc porównanie nie jest w pełni równe: A wymaga ponownej estymacji tła.
- **Żaden wariant nie usuwa** niedoboru na ulicach jednopasowych (0,78) ani nadmiaru na czterech ulicach (1,48). Przepustowość to tylko część przyczyny.

**Rekomendacja:** B i B2 odrzucić. A z poprawką `lanes=1` (jak w B2) i tłem estymowanym na tej sieci porównać z N1; bazę zmienić dopiero, gdy przewaga się utrzyma. Do decyzji użytkownika; do tego czasu baza = N1 (D14).
