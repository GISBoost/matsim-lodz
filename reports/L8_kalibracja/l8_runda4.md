# L8 runda 4: audyt przypięcia liczników, nowe tło, próbka 25%

Stan: 2026-12-12. Baza **bez zmian** (N1 + tło z CV, D14). Decyzja użytkownika z 2026-12-12: „narazie nie rób dalszych dopasowań”, więc runda kończy się na pomiarze trzech efektów. Szczegóły audytu: [audyt_licznikow.md](audyt_licznikow.md).

![wykres](runda4_wykres.png)

**Jak czytać.** Słupki to %RMSE wg FHWA (RMSE / średnia pomiaru), niżej = lepiej. Jasny i ciemny słupek tego samego koloru to seedy 4711 i 1. A = istniejące runy N1+CV z nowym przypięciem liczników, B = tło przeliczone po audycie (10%), C = to samo tło na próbce 25% (jeden seed). Źródło: `runda4_tabela.json`, skrypt `runda4_wykres.py`.

## Co zrobiono

| Krok | Wynik |
|---|---|
| 1. Audyt 124 przypięć (30 SMH, 94 GPR) | Zmieniły się 4: PD2 (walidacja), PD12 i PD18 (dopasowanie), 91858 (dopasowanie, zdublowane wiersze). Reguły R1–R4 jedna dla wszystkich punktów. PD4, PD17, PD24, PD26, 10056 przypięte poprawnie, rozjazd z pomiarem to sprawa modelu. |
| Tab. 3 | PDF nie definiuje SDR ulicy. Mapa 2018 odpowiada ~75. percentylowi przekrojów, nie medianie. Walidacja liczy teraz medianę, p75 i maksimum. |
| 2. Tło | Zmienił się link licznika dopasowania (PD12, 91858), więc tło przeliczone (`background_od_l8p_N1_*`, CV: lekkie τ = 15, 6 it.; ciężkie τ = 60, 1 it.). `od_warnings` bez zmian (S1 10,15 → 10,16, ciężkie 4,75 → 4,74). Plany 10%: 79 213 agentów (poprzednio 80 969), 25%: 198 033. |
| 3. GitHub Actions | Test (2 it.) przeszedł; potem 10% × 50 it. × seedy 4711 i 1 oraz 25% × 50 it. × seed 4711. Wszystkie trzy zielone, 0 stuck. |

## Zasoby (z `czas_pamiec.txt`)

| Run | Czas | Szczyt pamięci |
|---|---|---|
| 10%, s4711 | 44 min 23 s | 5,9 GB |
| 10%, s1 | 49 min 28 s | 8,3 GB |
| 25%, s4711 | 1 h 43 min | 11,3 GB (runner 16 GB) |

25% zmieściło się w limicie 6 h z dużym zapasem (prognoza z testu: 3,2–3,5 h, była zawyżona: 3,3 min/it. w teście wobec ~2 min/it. średnio w runie).

## Tabela (%RMSE, jeśli nie zaznaczono inaczej)

A = N1+CV z nowym przypięciem (runy `walidacja_v2_N1cv_*`, rewalidacja `walidacja_v3_N1cv_*`). Pełna tabela: [runda4_tabela.md](runda4_tabela.md).

| metryka | A s4711 | A s1 | B s4711 | B s1 | C 25% s4711 |
|---|---|---|---|---|---|
| GPR walidacja, lekkie (n=31) | 30,2 | 29,9 | 28,8 | 28,9 | 29,5 |
| SMH walidacja, lekkie (n=10) | 54,0 | 55,2 | 55,7 | 53,7 | 49,3 |
| walidacja ciężkie (n=41) | 28,4 | 28,5 | 28,4 | 28,5 | 27,8 |
| liczniki dopasowania, lekkie (n=83) | 22,5 | 23,5 | 24,0 | 24,5 | 24,0 |
| tab. 3, mediana przekrojów | 54,6 | 54,6 | 54,5 | 54,3 | 54,1 |
| tab. 3, p75 przekrojów | 45,6 | 45,7 | 45,8 | 45,5 | 46,1 |
| mapa 2018 (n=2910) | 41,8 | 42,0 | 41,0 | 41,0 | 40,1 |
| mapa 2018, mediana model/pomiar | 0,858 | 0,859 | 0,853 | 0,853 | 0,873 |
| klasa primary, suma model/pomiar | 1,072 | 1,082 | 1,083 | 1,071 | 1,043 |
| klasa secondary | 0,941 | 0,955 | 0,939 | 0,946 | 0,927 |
| klasa tertiary | 0,743 | 0,731 | 0,725 | 0,726 | 0,765 |
| screenline kordon miasta [%] | 3,6 | 3,3 | 1,9 | 1,4 | 2,9 |
| screenline kordon centrum [%] | −2,9 | −1,9 | −1,3 | −1,7 | −3,5 |
| screenline przekrój NS [%] | 8,7 | 10,5 | 9,3 | 9,5 | 7,9 |
| screenline przekrój EW [%] | 8,6 | 12,2 | 13,5 | 11,9 | 11,5 |
| screenlines, średni błąd bezwzględny [%] | 5,9 | 7,0 | 6,5 | 6,1 | 6,5 |
| 6–9 h: udział czasu jazdy w opóźnieniu [%] | 35,7 | 35,4 | 35,0 | 35,1 | 35,0 |
| przejazdy z opóźnieniem > 60 s [%] | 2,8 | 2,8 | 2,7 | 2,7 | 2,7 |
| linki przepełnione > 2× (próbka) | 149 | 134 | 133 | 125 | 131 |
| stuck | 0 | 0 | 0 | 0 | 0 |

## Trzy efekty osobno

Rozrzut seedów (s4711 vs s1) jest miarą szumu: w A i B 0,1–1,0 pp (GPR, ciężkie, mapa 2018, tab. 3), do 2 pp dla SMH (n = 10) i do 3,6 pp dla screenline EW.

**1. Przypięcie liczników (stare → nowe, ten sam run; z audytu).**

| metryka | stare s4711 / s1 | nowe s4711 / s1 |
|---|---|---|
| walidacja lekkie (41) | 38,4 / 38,5 | 36,4 / 36,7 |
| walidacja SMH (10) | 60,1 / 60,9 | 54,0 / 55,2 |
| walidacja GPR (31) | 30,2 / 29,9 | bez zmiany |
| dopasowanie lekkie (83) | 21,7 / 22,7 | 22,5 / 23,5 |
| tab. 3 mediana / p75 | 55,9 / 45,7 | 54,6 / 45,6 |

Poprawa SMH to jeden punkt (PD2: model 5,3 tys. → 11,1 tys. wobec 19,8 tys. pomiaru). To poprawna geometria, nie lepszy model. Dopasowanie pogorszyło się o 0,8 pp, bo wypadło sztuczne podwojenie celu na 91858.

**2. Nowe tło (B wobec A, 10%).** Różnice w granicach szumu seedów: GPR walidacja −1,4 / −1,0 pp (rozrzut A 0,3 pp, więc lekka poprawa, ale 31 punktów), SMH +1,7 / −1,5 pp (szum), ciężkie 0, mapa 2018 −0,8 / −1,0 pp, tab. 3 bez zmiany. **Pogorszenie na licznikach dopasowania: +1,5 / +1,0 pp** (22,5 → 24,0; 23,5 → 24,5). Tło ma wciąż ten sam model O-D; zmiana celu na 91858 i PD12 przesunęła kompromis, nie poprawiła go. Screenline EW rośnie (8,6 → 13,5 dla s4711, ale s1 11,9, więc szum). Wniosek: **nie ma dowodu, że nowe tło jest lepsze od starego**; jest poprawne co do celu.

**3. Próbka 25% (C wobec B s4711).** GPR +0,7 pp, ciężkie −0,6 pp, mapa 2018 −0,9 pp, tab. 3 p75 +0,3 pp: wszystko w granicach szumu seedów. SMH walidacja −6,4 pp (55,7 → 49,3), ale n = 10 i rozrzut 2 pp, nie wyciągam wniosku. Zmiany o znaku jednoznacznym i nietrywialnej skali: tertiary 0,725 → 0,765 i mapa 2018 mediana 0,853 → 0,873 (mniej niedoszacowania, spodziewane: 10% ma ziarnistość przepustowości 600 poj./h → 60 poj. próbki/h, 25% daje 150). Opóźnienie 6–9 h i stuck bez zmiany. Wynik jednego seeda, drugiego seeda 25% nie liczono (koszt 1 h 43 min).

Skalowanie 25%: suma natężeń z `link_volumes` 25% / 10% = 1,015 w teście (po poprawce `porownanie_v2.volumes`, ERRORS 16), klasy dróg w tej samej skali co 10%, więc skala jest poprawna.

## Zbieżność

Score średni wykonanego planu w it. 50: 46,73 (10%, s4711), 46,73 (s1), 46,61 (25%). Najgorszy plan: 44,0 / 43,7 / 38,6. Przy 25% najgorszy plan jest wyraźnie niżej: 50 iteracji może nie wystarczać do pełnego ustabilizowania na większej próbce. Nie sprawdzano, czy przy większej liczbie iteracji wynik się zmienia (maks. 50 it. z CLAUDE.md).

## Wnioski

1. **Przypięcie**: 4 z 124 błędne, poprawione regułami z geometrią/źródłem. Wynik walidacji SMH poprawił się o jeden punkt i nie jest dowodem lepszego modelu.
2. **Tło**: po zmianie celu przeliczone, bez mierzalnej poprawy ponad szum. Przeliczenie było konieczne dla spójności (cel 91858 i PD12), nie dla jakości.
3. **25%**: mieści się w limicie (1 h 43 min, 11,3 GB), nie zmienia wniosków ponad szum, lekko zmniejsza niedoszacowanie tertiary. Jeden seed.
4. **Tab. 3**: mediana przekrojów nie jest właściwym porównaniem; p75 przekrojów jest najbliżej SDR z mapy 2018 (patrz audyt). Model wciąż zaniża: mediana model/tab. 3 (p75) ≈ 0,57–0,60.
5. Dominujące błędy leżą w modelu popytu i sieci (PD24 ×4,7 za dużo, PD18 0,29, PD26 0,42, PD4 1,68), nie w przypięciu.

## Propozycja D15 (do akceptacji, baza bez zmian)

> **D15 (propozycja).** (a) Główną statystyką tab. 3 SMH jest p75 przekrojów ulicy zamiast mediany (mediana i maks. raportowane obok); (b) obowiązuje przypięcie liczników po audycie (R1–R4, `liczniki_linki.csv`), stare w `*_v1.csv`; (c) baza zostaje N1 + tło z CV; macierze `background_od_l8p_N1_*` nie zastępują `background_od_l8_N1_*` bez dowodu poprawy (rozstrzyga rozrzut seedów); (d) wynik końcowy raportujemy na 25% tylko po sprawdzeniu drugiego seeda.

Punkt (c) jest decyzją użytkownika: w tej rundzie nie przełączałem bazy.

## Czego nie sprawdzono

- Drugiego seeda dla 25% (jedna wartość, brak rozrzutu).
- Czy 50 iteracji wystarcza przy 25% (najgorszy plan 38,6 wobec 44,0).
- Wpływu nowego tła na każdą parę O-D (poza `od_warnings` i CV); SMH n = 10 nie rozstrzyga różnic < 2 pp.
- Definicji SDR w tab. 3 u autora SMH (PDF jej nie podaje); wniosek o p75 jest empiryczny, na Mapie 2018.
- Czasów przejazdu (bez danych porównawczych, TomTom wyłączony).

## Pliki

`runda4_tabela.{md,json}`, `runda4_wykres.png`, `runda4_porownanie.py`, `runda4_wykres.py`, `walidacja_l8p_s4711/`, `walidacja_l8p_s1/`, `walidacja_l8p25_s4711/` (bez `link_volumes.csv.gz`, w artefaktach GHA: runy 48957923894 i 48958934433), workflow `.github/workflows/l8-runda4.yml`, wejścia w release `l8-inputs-v2`.
