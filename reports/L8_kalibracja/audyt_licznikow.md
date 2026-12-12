# Audyt przypięcia liczników SMH i GPR do linków (L8 runda 4, krok 1)

Skrypt: `reports/L8_kalibracja/audyt_licznikow.py`; tabela per licznik: `audyt_licznikow.csv` (124 liczniki), tab. 3: `audyt_licznikow_tab3.csv`, `audyt_licznikow.json`; mapa: `audyt_licznikow.png`. Przypięcie przed audytem: `scenarios/lodz/validation/liczniki_linki_v1.csv` i `walidacja_tab3_v1.csv`; po audycie: pliki bez sufiksu (generator `pipeline/pomiary_lodz.py`, podział dopasowanie/walidacja i seed bez zmian, D5). Bez runów MATSim; model z istniejących runów N1 + tło z CV (2 seedy), rewalidowanych ze starym i nowym przypięciem.

![mapa](audyt_licznikow.png)

**Jak czytać wykres.** Lewy panel: położenie liczników (kwadrat = GPR 2025, trójkąt = SMH 2022); pomarańczowe = przypięcie zmienione przez audyt, niebieskie = bez zmiany, białe podpisy = podejrzane punkty z rundy 3 (10056 leży poza kadrem). Prawy panel: dla ulic z tab. 3 SMH liczymy percentyl wartości Mapy 2018 na przekrojach ulicy (50 = mediana, 100 = maksimum); zielona = suma wartości z mapy / suma tab. 3, pomarańczowa = %RMSE względem tab. 3. Bez modelu.

## Wnioski

1. **Z 124 liczników zmieniły się 4** (wszystkie przez regułę geometryczną albo błąd w danych, żadna przez zgodność z modelem): PD12, PD18, 91858 (dopasowanie) i PD2 (walidacja). Pozostałe 120 przypięć zostało po sprawdzeniu.
2. **Podejrzane punkty z rundy 3 (PD4, PD17, PD24, PD26, 10056) są przypięte poprawnie**: dwie jezdnie jednokierunkowe albo para linków obu kierunków, bez pominiętych jezdni równoległych. Ich rozjazd z pomiarem to sprawa modelu (PD24: pomiar 2,7 tys., mapa 2018 2,7 tys., model 12,2 tys.; PD26 i PD4: mapa 2018 też rozjeżdża się z pomiarem, 13 vs 26,6 tys. i 58 vs 27 tys.). PD18 było błędem (niżej).
3. **Duża korekta Cadyts na 91858 (+1,8) była artefaktem**: punkty P i L tego odcinka GPR mają te same współrzędne, więc te same dwa linki weszły dwa razy i cel (`cadyts_counts.py` sumuje po linku) był 2 × pomiar.
4. **Tab. 3: PDF nie definiuje SDR ulicy**, a dane mówią, że to nie mediana: mediana przekrojów ulicy na Mapie 2018 to 0,72 tab. 3, 75. percentyl 0,82, maksimum 1,10; w 20 z 20 ulic z punktem SMH wartość z tab. 3 jest ≥ pomiaru (mediana ilorazu 1,44). Mediana po fragmentach zaniża więc oczekiwanie o ok. 25–30%.
5. **Efekt na walidację istniejących runów** (2 seedy, stare → nowe przypięcie): walidacja SMH lekkie 60,1 / 60,9 → 54,0 / 55,2%, walidacja ogółem lekkie 38,4 / 38,5 → 36,4 / 36,7%, GPR bez zmiany (30,2 / 29,9%), liczniki dopasowania 21,7 / 22,7 → 22,5 / 23,5%. **Poprawa SMH w walidacji pochodzi z jednego punktu (PD2, model 5,3 → 11,1 tys. wobec pomiaru 19,8 tys.), więc nie jest dowodem lepszego modelu.** Mapa 2018 bez zmiany (inne dane).
6. **Krok 2 jest potrzebny**: zmienił się link licznika dopasowania (PD12) i cele PD18; tło przeliczone (`background_od_l8p_N1_*`).

## Reguły (jedna dla wszystkich punktów)

| nr | reguła | dowód | dotyczy |
|---|---|---|---|
| R1 | Punkt SMH przypinamy do najbliższego linku głównego; przy remisie (różnica odległości ≤ 5 m) wygrywa wyższa klasa | współrzędne punktów w PDF (tab. 17) i JSON różnią się do 5,3 m (4 z 30 punktów > 1 m), więc różnica 1 m nie rozstrzyga | PD2: Łupkowa (tertiary, odcinek 68 m) 16 m, Strykowska (DK14, primary) 17 m; pomiar 21,1 tys./dobę, Mapa 2018 w tym miejscu 21,3 tys. |
| R2 | Łącznice `*_link` mają niższy priorytet niż zwykły link tej samej klasy | OSM: `highway=*_link` to zjazd/łącznica, nie jezdnia | PD12: zamiast jezdni DK14 (primary, ref 14, 16 m) wybrana łącznica primary_link (10 m) |
| R3 | Jedyny znaleziony link z `oneway=yes` w OSM, bez drugiej jezdni w promieniu 2 × 60 m: cały pomiar (udział 1,0 zamiast 0,5) | OSM `oneway=yes`; pomiar SMH obejmuje oba kierunki, a tu istnieje jeden | PD18 Retkińska; pomiar 15,1 tys., Mapa 2018 16,7 tys. (zgodna z udziałem 1,0, nie 0,5) |
| R4 | Wiersze (odcinek, link) bez duplikatów | te same współrzędne P i L (`gpr_punkty.csv`) | 91858: 4 wiersze → 2 (poprawione też w `g5_gpr.py`) |

Czego **nie** zmieniałem: linków dlatego, że model się nie zgadza; podziału dopasowanie/walidacja; tolerancji 5 m pod efekt (wartość z różnicy PDF–JSON, 5,3 m). Czułość: dla tolerancji 2, 3 i 5 m zmienia się tylko PD2; od 8 m dochodzi PD12 (który i tak zmienia R2).

## SMH tab. 18 (30 punktów)

Źródło nie podaje nazw ulic punktów (PDF: tylko współrzędne EPSG:2177, JSON: `PKT_NAME`, `TERYT`, `SRC_VAL`), więc nazwa pochodzi z OSM linku. Odległość = od punktu do najdalszego z użytych linków (punkt stoi przy elewacji, jezdnia po drugiej stronie jest dalej; PD11 116 m, bo link „Kolumny” to cięciwa 1271 m na łuku, jedyny link główny w pobliżu). „Pominięte” = linki równoległe z przekroju 2 × 60 m, których reguła „jeden link na kierunek” nie użyła. Pomiar = doba 6–22 + 22–6, wszystkie pojazdy, oba kierunki; Mapa 2018 = SDR szacowane w promieniu 100 m (puste: brak odcinka). Modele: lekkie [poj./dobę], średnia 2 seedów, **dla sumy linków licznika** (cel to pomiar × udział kierunku, kolumna „cel”).

| punkt | zbiór | ulica (OSM) | klasa | odl. [m] | kierunki | pominięte | pomiar | Mapa 2018 | model (stare) | model (nowe) | cel (lekkie) | |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PD1 | walid. | Brzezińska | primary | 13 | 2 | 0 | 17 722 |  | 13 570 | 13 570 | 16 594 |  |
| PD2 | walid. | Strykowska | primary | 17 | 2 | 2 | 21 137 | 21 324 | 5 325 | 11 130 | 19 786 | **zmiana** |
| PD3 | dop. | Rokicińska | secondary | 36 | 2 × oneway | 0 | 35 809 | 37 304 | 35 325 | 35 325 | 33 169 |  |
| PD4 | dop. | Al. Włókniarzy | primary | 32 | 2 × oneway | 0 | 27 130 | 58 224 | 40 120 | 40 120 | 23 845 |  |
| PD5 | dop. | Aleksandrowska | primary | 40 | 2 × oneway | 0 | 26 960 | 29 356 | 23 955 | 23 955 | 25 919 |  |
| PD6 | walid. | Zgierska | primary | 26 | 2 × oneway | 0 | 24 486 | 29 960 | 25 180 | 25 180 | 23 342 |  |
| PD7 | dop. | Pomorska | tertiary | 14 | 2 | 0 | 12 463 |  | 8 295 | 8 295 | 12 076 |  |
| PD8 | dop. | Stanisława Przybyszewskiego | secondary | 45 | 2 × oneway | 0 | 10 891 | 20 025 | 21 630 | 21 630 | 10 055 |  |
| PD9 | dop. | Generała Jarosława Dąbrowskiego | secondary | 41 | 2 × oneway | 0 | 30 273 | 25 084 | 25 960 | 25 960 | 28 740 |  |
| PD10 | dop. | Rzgowska | secondary | 42 | 2 × oneway | 0 | 22 560 | 24 664 | 21 065 | 21 065 | 21 338 |  |
| PD11 | dop. | Kolumny | tertiary | 116 | 2 | 0 | 15 395 | 17 840 | 12 830 | 12 830 | 14 540 |  |
| PD12 | dop. | DK14 (bez nazwy w OSM) | primary | 38 | 2 × oneway | 2 | 35 690 | 30 368 | 25 795 | 26 710 | 33 863 | **zmiana** |
| PD13 | dop. | Obywatelska | secondary | 30 | 2 × oneway | 0 | 16 143 | 26 200 | 18 845 | 18 845 | 15 471 |  |
| PD14 | walid. | Maratońska | secondary | 14 | 2 | 0 | 21 024 | 24 888 | 13 950 | 13 950 | 19 747 |  |
| PD15 | dop. | Konstantynowska | secondary | 14 | 2 | 0 | 18 297 | 18 592 | 14 805 | 14 805 | 16 549 |  |
| PD16 | dop. | Al. Marszałka Edwarda Śmigłego-Rydza | primary | 39 | 2 × oneway | 0 | 21 270 | 22 416 | 26 745 | 26 745 | 19 953 |  |
| PD17 | walid. | Al. Marszałka Edwarda Śmigłego-Rydza | primary | 38 | 2 × oneway | 0 | 24 683 | 28 768 | 42 515 | 42 515 | 23 832 |  |
| PD18 | dop. | Retkińska | tertiary | 14 | 1 (oneway) | 0 | 15 101 | 16 744 | 3 850 | 3 850 | 13 149 | **zmiana** |
| PD19 | dop. | Wojska Polskiego | secondary | 9 | 2 | 0 | 7 702 | 16 728 | 11 480 | 11 480 | 7 668 |  |
| PD20 | walid. | Rąbieńska | tertiary | 19 | 2 | 0 | 10 351 |  | 5 150 | 5 150 | 10 227 |  |
| PD21 | dop. | Rokicińska | secondary | 42 | 2 × oneway | 0 | 41 044 | 50 692 | 36 345 | 36 345 | 38 241 |  |
| PD22 | walid. | Alojzego Felińskiego | tertiary | 17 | 2 | 0 | 7 775 | 2 008 | 7 455 | 7 455 | 7 252 |  |
| PD23 | walid. | Wólczańska | tertiary | 9 | 2 | 0 | 8 888 | 6 160 | 7 295 | 7 295 | 8 648 |  |
| PD24 | walid. | Jana Kilińskiego | tertiary | 7 | 2 | 0 | 2 724 | 2 748 | 12 220 | 12 220 | 2 598 |  |
| PD25 | dop. | Wschodnia | tertiary | 5 | 2 | 0 | 9 503 | 11 168 | 9 160 | 9 160 | 9 479 |  |
| PD26 | dop. | Al. Księdza Kardynała Stefana Wyszyńskiego | tertiary | 39 | 2 × oneway | 0 | 26 642 | 12 976 | 9 950 | 9 950 | 23 477 |  |
| PD27 | dop. | Janusza Kusocińskiego | tertiary | 15 | 2 | 0 | 8 563 | 7 272 | 3 810 | 3 810 | 7 596 |  |
| PD28 | dop. | Al. Marszałka Józefa Piłsudskiego | secondary | 38 | 2 × oneway | 0 | 48 019 | 60 300 | 45 410 | 45 410 | 46 185 |  |
| PD29 | dop. | Al. Ofiar Terroryzmu 11 Września | tertiary | 25 | 2 × oneway | 0 | 11 941 | 10 124 | 8 830 | 8 830 | 9 070 |  |
| PD30 | walid. | Al. Hetmańska | tertiary | 27 | 2 | 0 | 9 626 |  | 8 025 | 8 025 | 8 803 |  |

Obserwacje:
- 29 z 30 punktów ma oba kierunki (przy ulicach dwujezdniowych dwa linki jednokierunkowe, po jednym na kierunek). Pole „pominięte” zawiera linki przecinające przekrój (skrzyżowania, łącznice, sąsiednie odcinki tej samej drogi); po poprawkach nie znalazłem wśród nich drugiej jezdni tej samej drogi, ale sprawdzenie jest regułą (nazwa lub ref + kierunek), nie oglądem w QGIS.
- Iloraz model / cel (nowe przypięcie): poniżej 0,6 PD2 (0,56), PD18 (0,29), PD20 (0,50), PD26 (0,42), PD27 (0,50); powyżej 1,5 PD4 (1,68), PD8 (2,15), PD17 (1,78), PD24 (4,70). Po poprawkach żaden z nich nie ma wykrytego błędu przypięcia, więc to wskazówki o sieci i popycie (PD8 Przybyszewskiego, PD24 Kilińskiego), nie o liczniku.

## GPR 2025 (94 odcinki)

- Po poprawce każdy odcinek ma 2 linki, po jednym na kierunek (przed: 91858 miał 4 wiersze).
- Numer drogi ze źródła zgadza się z `ref` OSM w 93 z 94 odcinków; 91931 („ul. Wojska Polskiego (DK72)”, link Konstantynowska, DW475): punkt leży 0,4 m od osi linku, brak dowodu na inny link, bez zmiany.
- Odległość punktu od linku: mediana 3,1 m, maks. 36,1 m (A2, jezdnie dwie, reguła 150 m dla A/S); 2 odcinki > 30 m, oba na A2.
- 10056 (DW703, granica sieci): para linków 11647205510001 r (wjazd) / f (wyjazd), punkt 26 m za końcem linku; przypięcie zgodne z `border_links.csv`. Model 520 wobec celu 3,4 tys. to problem estymacji tła na tej strefie, nie przypięcia.

## Tab. 3 SMH 2022: co znaczy SDR ulicy

- PDF (s. 13–15) podaje tylko „Dobowe natężenie pojazdów na drogach głównych”, wartość na ulicę, i że natężenie „określono na podstawie pomiarów w ramach niniejszego opracowania”. Słów „średnie”, „maksymalne”, „uśrednione” w opisie nie ma. Definicji nie ma w źródle.
- 21 ulic w 10 grupach ma identyczną wartość (Piłsudskiego i Rokicińska 71 154; Włókniarzy i Jana Pawła II 68 704; Brzezińska, Pomorska, Wojska Polskiego 23 542): jedna wartość na ciąg ulic, nie na odcinek.
- Wartość z tab. 3 względem Mapy 2018 (72 ulice z ≥ 3 przekrojami, bez modelu):

| statystyka przekrojów ulicy na Mapie 2018 | suma / suma tab. 3 | %RMSE |
|---|---|---|
| mediana (50.) | 0,72 | 35,0% |
| 60. | 0,76 | 31,3% |
| 75. | 0,82 | 30,3% |
| 90. | 0,91 | 32,4% |
| maksimum | 1,10 | 46,6% |

- Najmniejszy błąd przy 75. percentylu (plateau 60.–90.); maksimum zawyża, mediana zaniża. W 20 z 20 ulic z punktem SMH (tab. 18) wartość z tab. 3 ≥ pomiar punktu (mediana ilorazu 1,44).
- **Wniosek:** mediana po fragmentach nie jest właściwym porównaniem, bo tab. 3 to wartość z górnej części ciągu (przybliżenie: 75. percentyl, bez dowodu ze źródła). `walidacja_lodz.py` raportuje teraz medianę, 75. percentyl i maksimum; do D15 proponuję 75. percentyl jako główną statystykę, mediana zostaje dla porównań ze starymi wynikami. Model względem tab. 3, %RMSE (s4711 / s1): mediana 54,6 / 54,6, p75 45,6 / 45,7, maksimum 36,3 / 36,5; mediana ilorazu model/tab. 3: 0,50 / 0,48 (mediana), 0,60 / 0,59 (p75).

## Rewalidacja istniejących runów N1 + tło z CV (10%, 50 it.)

`output/lodz_10pct_l8_N1_s4711` i `_s1`, `pipeline/walidacja_lodz.py`; nowe: `walidacja_v3_N1cv_s*`, stare: te same dane z `LICZNIKI=liczniki_linki_v1.csv TAB3=walidacja_tab3_v1.csv` (odtwarza `walidacja_v2_*` co do 0,1 pp).

| %RMSE (n) | stare s4711 / s1 | nowe s4711 / s1 |
|---|---|---|
| liczniki dopasowania, lekkie (83) | 21,7 / 22,7 | 22,5 / 23,5 |
| walidacja lekkie (41) | 38,4 / 38,5 | 36,4 / 36,7 |
| z tego SMH (10) | 60,1 / 60,9 | 54,0 / 55,2 |
| z tego GPR (31) | 30,2 / 29,9 | 30,2 / 29,9 |
| walidacja ciężkie (41) | 29,3 / 29,5 | 28,4 / 28,5 |
| liczniki dopasowania, ciężkie (83) | 24,4 / 24,0 | 25,5 / 25,0 |
| tab. 3, mediana (74) | 55,9 / 55,8 | 54,6 / 54,6 |
| tab. 3, p75 (74) | 45,7 / 45,8 | 45,6 / 45,7 |
| mapa 2018 (2 910) | 41,8 / 42,0 | 41,8 / 42,0 |

Dopasowanie wygląda gorzej o 0,8 pp, bo macierz tła była dopasowana do starych celów (PD18 z połową pomiaru, PD12 na łącznicy); to nie jest regres modelu.

## Czego nie sprawdzono

- Przypięć w QGIS na podkładzie (tylko geometria skryptem); jedyne dowody wizualne to mapa wyżej.
- Że OSM `oneway=yes` przy PD18 oznacza jednokierunkowość w terenie w 2022 (dowód tylko z OSM wersji `lodzkie-261015`); Mapa 2018 (16,7 tys. wobec 15,1 tys.) jest zgodna z udziałem 1,0.
- Czy punkt SMH naprawdę mierzył tylko jezdnię przy elewacji w miejscach z dwiema jezdniami (zakładamy oba kierunki, jak w generatorze).
- Mapy 2018 na PD1, PD7, PD20, PD30: brak odcinka w promieniu 100 m.
