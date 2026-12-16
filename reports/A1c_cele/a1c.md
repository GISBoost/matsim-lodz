# A1c: cele podróży wg funkcji odległości dla Łodzi

Plan: [plan_a1c_cele.md](../../docs/projekt/plan_a1c_cele.md), literatura: [lit_odleglosci.md](../../docs/research/lit_odleglosci.md).

## C1: plany (2026-12-14, lokalnie)

Włącza je `day_plans=on day_dest=gravity` (`pipeline/plans.py`). Waga celu = atrakcyjność × L^b · exp(c·L), parametry Rudnicki 2014, Łódź 2000.

| linia prosta [km] | A1b (czas EMP) | A1c Łódź 2000 | A1c Kraków 2003 |
|---|---|---|---|
| podróże | 115001 | 115001 | 115001 |
| średnia | 6,0 | 3,5 | 3,6 |
| mediana | 5,6 | 2,8 | 3,1 |
| < 1 km % | 12,9 | 20,3 | 17,1 |
| > 8 km % | 29,8 | 8,6 | 7,7 |
| dom–praca | 7,5 | 4,8 | 4,9 |
| dom–szkoła SP | 5,8 | 2,2 | 3,2 |
| dom–szkoła PP | 5,4 | 2,7 | 3,4 |
| dom–szkoła UNI | 5,6 | 3,7 | 3,9 |
| dom–shop | 4,4 | 2,7 | 2,5 |
| dom–service | 5,4 | 3,1 | 3,0 |
| dom–leisure | 6,1 | 3,2 | 3,1 |
| dom–visit | 7,0 | 2,7 | 2,6 |
| dom–health | 6,4 | 3,1 | 3,0 |
| dom–escort | 4,1 | 2,6 | 2,5 |
| dom–business | 10,4 | 3,1 | 2,9 |

Plany 10%, skrypt `porownanie.py`. W kolumnie A1b szkoły mają jeszcze stare, błędne położenie.

| bramka C1 | wynik |
|---|---|
| `emp_time` odtwarza A1b | ✅ sha256 planów 1% identyczny (ze starym plikiem szkół, dziś `szkoly_lodz_old.csv`) |
| dom–praca zgodne z wartością oczekiwaną | ✅ 4,8 km wobec 4,81 km ze wzoru. Plan podawał 5,2 km, bo prototyp brał rozkład miejsc pracy z planów A1b, a nie z budynków |
| ruchliwość, odsetek bez podróży, pary celów | jak A1b (pary maks. 1,10 pp: kryterium 1 pp niespełnione już w A1b) |
| korelacja uczniów ze szkołami SIO | ✅ SP 0,98, PP 0,96 (A1b: 0,93 / 0,96) |
| test 2 iteracji | ✅ rc 0 |

**Odstępstwo od planu:** szkoły też dostały wyrównanie liczby miejsc (w planie tylko praca). Bez niego korelacja z SIO spadała do 0,84 / 0,86.

Czas podróży w samych planach (odległość / założona prędkość) ma TV 0,229 wobec 0,195 w A1b. Ten wskaźnik zakłada auto 23 km/h w linii prostej, czego symulacja nie potwierdza. Rozstrzyga czas z symulacji (C2).

## Błąd znaleziony po drodze: szkoły poza Łodzią

54 z 305 szkół (16 tys. z 92,7 tys. miejsc) stało w A1 i A1b poza miastem, nawet 33 km od domów uczniów, bo adres dopasował się do ulicy o tej samej nazwie w innej gminie. Przesunięto 53 szkoły (mediana 19,7 km); skrypt przerywa teraz pracę, gdy szkoła wypada poza miasto. **Wyniki A3, A4 i A5 liczono ze złymi położeniami** (ok. 1,4 tys. z 13 tys. przyjazdów do szkół w próbce A1b).

## C2: run 10% × 50 iteracji ze starymi stałymi trybów (2026-12-14)

Run GHA 49381690889, seed 1 (seed 4711 padł na imporcie rozkładu, ERRORS 26). Pasażer jeszcze ze stałą prędkością 30 km/h (poprawka D19 wchodzi od C3).

| bramka | A5 (stare cele, seed 1) | C2 | wymagane | wynik |
|---|---|---|---|---|
| odchyłka rozkładu czasu od GUS (TV) | 0,233 (seed 4711) | **0,115** | < 0,235 | zaliczone |
| podróże > 40 min | 32,6% (seed 4711) | 13,3% | GUS 16,9% | – |
| punkty przekroczone bez tła (ze 124) | 15 | **7** | < 15 | zaliczone |
| mediana model/pomiar, mapa 2018 | 0,97 | **0,70** | ≥ 0,85 | **niezaliczone** |

| %RMSE (mediana model/pomiar) | GPR dopas. | GPR walid. | SMH dopas. | SMH walid. | ciężkie walid. | tab. 3 | mapa 2018 |
|---|---|---|---|---|---|---|---|
| A5 | 21,7% (0,89) | 28,3% (0,90) | 49,9% (1,08) | 61,6% (0,90) | 30,4% (0,84) | 41,7% (0,66) | 45,3% (0,97) |
| C2 | 25,7% (0,88) | 32,5% (0,88) | 35,9% (0,85) | 38,5% (0,68) | 30,3% (0,84) | 55,9% (0,47) | 45,9% (0,70) |

- Czas podróży i SMH wyraźnie lepsze, na ulicach miejskich za mało aut.
- Część niedoboru to tryby: stare stałe przy krótszych podróżach dają 37,9% kierowców zamiast 46% (pieszo 27,2% zamiast 16%). Mieszkańcy robią autem 2,9 mln km na dobę. Po dojściu do 46% będzie ich więcej; czy mediana wróci do 0,85, pokaże C3.
- Tło jest jeszcze z A5, dobrane do dłuższych podróży. Nowe powstaje w C4.
- Popytu nie podkręcamy pod liczniki (plan, ryzyka).

## C3: stałe trybów na nowych planach, dwa warianty (2026-12-15)

Runy GHA [49397207868](https://github.com/GISBoost/matsim-lodz/actions/runs/49397207868) (`base`: dotychczasowe funkcje użyteczności) i [49397244599](https://github.com/GISBoost/matsim-lodz/actions/runs/49397244599) (`berlin7`: indywidualne upodobania do trybów i parametry Open Berlin 7.0, D20). Po 8 rund × 50 iteracji, potem 2 przebiegi kontrolne (seed 4711 i 1). Pasażer jedzie już po sieci z korkami (D19).

| % podróży mieszkańców | kierowca | pasażer | komunikacja | pieszo | rower | maks. odchyłka |
|---|---|---|---|---|---|---|
| cel S2 | 46 | 12 | 20 | 16 | 6 | – |
| base, seed 4711 / 1 | 46,6 / 46,0 | 11,9 / 11,9 | 19,8 / 20,1 | 15,9 / 16,1 | 5,8 / 5,9 | 0,64 / 0,14 pp |
| berlin7, seed 4711 / 1 | 47,1 / 46,7 | 11,7 / 11,7 | 19,6 / 19,8 | 15,7 / 15,9 | 5,8 / 5,9 | **1,10** / 0,73 pp |
| stałe base (`c3_base/asc.json`) | 0,487 | −1,850 | 0,300 | 0 | −1,628 | |
| stałe berlin7 (`c3_b7/asc.json`) | 1,748 | −3,588 | 0,130 | 0 | −1,698 | |

Stałe w berlin7 są większe co do modułu, bo rozrzut upodobań (σ pasażera 2,86) przesuwa średnią użyteczność. Kryterium ±1 pp: base spełnia, berlin7 przekracza o 0,1 pp w jednym seedzie (kierowca; w ostatnich 10 iteracjach udział auta waha się o 3,4 pp).

### Porównanie wariantów

| miara | C2 (stałe A4) | C3 base | C3 berlin7 | cel / źródło |
|---|---|---|---|---|
| odchyłka rozkładu czasu od GUS (TV), seed 4711 / 1 | 0,115 | 0,114 / 0,115 | **0,107 / 0,106** | < 0,235 |
| podróże > 40 min | 13,3% | 9,4% | 12,3% | GUS 16,9% |
| pieszo w podróżach < 1 km | – | 60% | 50% | brak pomiaru dla Łodzi |
| auto w podróżach < 1 km | – | 26% | 31% | brak pomiaru dla Łodzi |
| średnia odległość rowerem (linia prosta) | 5,1 km | 3,0 km | 2,9 km | EMP 4,7 km (Francja, po sieci) |
| średnia odległość pasażer | – | 4,7 km | 4,1 km | – |
| średni czas komunikacją | – | 29 min | 33 min | – |

%RMSE wg FHWA, w nawiasie mediana model/pomiar, w drugim wierszu SQV (Friedrich 2019, f = 10 000; 1 = idealnie). Średnia 2 seedów, tło jeszcze z A5.

| run | GPR dopas. | GPR walid. | SMH dopas. | SMH walid. | ciężkie walid. | tab. 3 | mapa 2018 |
|---|---|---|---|---|---|---|---|
| C2 (seed 1) | 25,7% (0,88) | 32,5% (0,88) | 35,9% (0,85) | 38,5% (0,68) | 30,3% (0,84) | 55,9% (0,47) | 45,9% (0,70) |
| C3 base | 25,0% (0,87) | 31,9% (0,88) | 34,0% (0,88) | 42,2% (0,75) | 30,1% (0,84) | 51,5% (0,49) | 42,3% (**0,77**) |
| SQV | 0,84 | 0,77 | 0,76 | 0,71 | 0,90 | 0,59 | 0,70 |
| C3 berlin7 | 25,2% (0,87) | 32,0% (0,88) | 34,1% (0,87) | 41,3% (0,75) | 30,6% (0,85) | 52,2% (0,49) | 42,8% (**0,76**) |
| SQV | 0,84 | 0,77 | 0,75 | 0,71 | 0,90 | 0,58 | 0,70 |

Tab. 3: p75 przekrojów ulicy, ciężkie: GPR + SMH razem (jak w A5). Walidacja: `walidacja_c3_{base,b7}/`.

![C3 base](c3_base/asc.png)
![C3 berlin7](c3_b7/asc.png)

**Jak czytać wykresy.** Lewy górny: linie = udziały w kolejnych rundach, przerywane = cel S2. Prawy górny: szare = cel, kolorowe = dwa przebiegi kontrolne. Dół: każdy słupek to 100% podróży w grupie (średnia 2 seedów), n = podróże w próbce 10%, odległość w linii prostej. Rysuje `reports/A4_asc/wykres.py <katalog> <run>`.

### Wnioski

- **Na ulicach oba warianty są takie same** (różnice 0,1–0,9 pp, poniżej rozrzutu seedów). Mapa 2018: mediana 0,70 → 0,76–0,77, nadal poniżej bramki 0,85. Dojście do 46% kierowców pomogło, ale nie wystarczyło; dalej C4 (nowe tło).
- **berlin7 lepiej odtwarza czasy podróży** (TV 0,107 wobec 0,115, podróże > 40 min 12,3% wobec 9,4%, GUS 16,9%), bo część osób wybiera komunikację mimo dłuższego czasu.
- **berlin7 gorzej na krótkich trasach**: auto w 31% podróży poniżej 1 km wobec 26% w base. Osoby z dużym upodobaniem do auta jadą nim wszędzie. Pomiaru dla Łodzi brak, więc nie wiadomo, który wariant jest bliżej.
- Literatura: Rakow (2026) wprowadza upodobania głównie dla realnej reakcji na zmiany oferty (elastyczność), nie dla lepszego dopasowania stanu obecnego. U nas dopasowanie stanu obecnego wychodzi podobne, więc o wyborze decyduje to, do czego model ma służyć (scenariusze zmian → berlin7).
- Rower: średnia 2,9–3,0 km zamiast 5,1 km w C2. Wcześniejsza anomalia (rower opłacalny tylko na długich trasach, jak w przykładzie Meksyku u Rakowa) zniknęła razem z krótszymi podróżami i wyższą stałą.

**Wybór do C4: berlin7** (rekomendacja, do akceptacji). Tło liczone z eventów jednego wariantu; przy różnicach natężeń poniżej rozrzutu seedów zamiana wariantu nie zmieni tła ponad szum.

## C4: nowe tło z eventów C3 berlin7 (2026-12-15)

Kroki jak w A5: ruch bez tła z eventów obu przebiegów kontrolnych (`nobg_links.py`), estymacja lekkich (`background_od.py cls=lcv prior=all cv=5 taus=15,30,60`), ciężkie bez zmian (`background_od_a5_heavy.csv`), plany: mieszkańcy i dojeżdżający ze stanu C3 berlin7 po rundzie 8 + nowe tło (`swap_background.py`).

| macierz lekkich | podróże/dobę | CV %RMSE (τ = 15) | iteracje | `od_warnings` |
|---|---|---|---|---|
| `a5` (stare cele) | 439 069 | 49,6 | 6 | bez flag |
| **`a1c_c4`** (bez atlasu) | 413 234 | 43,8 | 3 | bez flag (S1 4,3) |
| `a1c_c4a0.1` (atlas, waga 0,1) | 417 870 | **43,2** | 4 | bez flag (S1 5,7) |
| atlas, waga 0,25 / 0,5 / 1 | 389 tys. / 345 tys. / 277 tys. | 44,0 / 44,6 / 45,0 | 3 / 2 / 1 | – |

CV wybiera wagę atlasu 0,1, tak jak w próbie na danych A5. Sam atlas nie jest częścią CV (liczone tylko na licznikach GPR/SMH dopasowania).

**Punkty przekroczone przez sam ruch bez tła: 8 ze 124** (A5: 15). Zostały: PD24 4,3×, odcinek GPR 10064 (droga 705) 3,2×, PD8 1,7×, PD19 1,7×, PD4 1,5×, PD17 1,3×, 91605 1,2×, PD16 1,0×.

Plany: 63 635 mieszkańców i dojeżdżających (ci sami co w stanie C3, każdy z pojazdem), tło 41 323 (atlas: 41 787), ciężkie 6 537. Test lokalny 2 iteracji: rc 0, `check_events` ok.

Następny krok: run `a5.yml` mode=full, `asc=reports/A1c_cele/c3_b7/asc.json`, `utility=berlin7`, 2 seedy na wariant.

### Wyniki C4 (runy 49601484231 i 49603760470, 2 seedy MATSim, z autobusami ZDiT, D22)

%RMSE lekkich wg FHWA, w nawiasie mediana model/pomiar. Bramka D23: walidacja GPR i SMH nie gorsza od porównania o więcej niż rozrzut seedów planów.

| wariant | GPR dopas. | **GPR walid.** | SMH dopas. | **SMH walid.** | ciężkie walid. | tab. 3 (p75) | mapa 2018 |
|---|---|---|---|---|---|---|---|
| baza N1 (tylko auto) | 15,3% (0,91) | 30,0% (0,93) | 31,7% (0,96) | 54,6% (0,88) | 27,4% (0,86) | 45,0% (0,61) | 41,7% (0,87) |
| C3 berlin7, tło A5 | 25,2% (0,87) | 32,0% (0,88) | 34,1% (0,87) | 41,3% (0,75) | 29,8% (0,91) | 51,5% (0,50) | 42,2% (0,77) |
| **C4, tło bez atlasu** | 25,1% (0,86) | **29,8%** (0,87) | 33,8% (0,92) | **42,6%** (0,76) | 30,0% (0,88) | 49,3% (0,53) | 41,3% (0,81) |
| C4, tło z atlasem 0,1 | 24,3% (0,86) | 28,4% (0,88) | 36,2% (0,91) | 41,4% (0,77) | 30,5% (0,93) | 50,0% (0,51) | 39,7% (0,79) |
| rozrzut 3 seedów planów | 0,4 pp | **0,3 pp** | 1,2 pp | **1,4 pp** | 0,8 pp | 0,0 pp | 0,2 pp |

Udziały: C4 46,8 / 11,7 / 19,8 / 15,8 / 5,9 (maks. odchyłka 0,86 pp), atlas 46,9 / 11,8 / 19,6 / 15,8 / 6,0; 0 stuck.

- **C4 przechodzi bramkę D23.** GPR walidacja 29,8% wobec 30,0% w bazie N1, SMH walidacja 42,6% wobec 54,6%. Względem C3 (stare tło) GPR −2,2 pp, ponad rozrzut.
- **Mapa 2018: mediana 0,81** (po korekcie mapy ÷ 1,05: 0,85). Do tej pory najbliżej bazy N1 (0,87).
- **Atlas:** GPR walidacja −1,4 pp (ponad rozrzut 0,3), SMH walidacja −1,2 pp (**poniżej** rozrzutu 1,4), SMH dopasowanie +2,4 pp gorzej. Kryterium D18 (poprawa SMH ponad rozrzut) **niespełnione**. Mapa 39,7% nie jest w tym wariancie niezależna.
- Tło ciężkie w C4 jest jeszcze ze starej macierzy A5. Z nową macierzą (autobusy jako znana część celu) liczy się run C4b [49657475020](https://github.com/GISBoost/matsim-lodz/actions/runs/49657475020).

### Rozrzut seedów planów (przegląd, ryzyko 1)

Runy 49608113937, 49608144283, 49608175487: trzy zestawy planów (seed planów, wyjść i planów dnia 4711/41/32, 1, 2), ta sama macierz tła, stałe C3 berlin7, **zimny start**, po 2 seedy MATSim. Wiersze z tabeli wyżej, średnie z 2 seedów MATSim:

| seed planów | GPR walid. | SMH walid. | mapa 2018 | kierowca |
|---|---|---|---|---|
| 4711 | 30,5% | 37,0% | 43,7% | 39,9% |
| 1 | 30,5% | 36,5% | 43,8% | 39,8% |
| 2 | 30,8% | 37,9% | 43,6% | 39,6% |

Rozrzut seedów planów w Łodzi jest mały (0,3 pp GPR, 1,4 pp SMH), tego samego rzędu co seedy MATSim. Wcześniejsze werdykty „ponad rozrzut” zostają. W Kutnie rozrzut był większy, bo jest tam mniej agentów i liczników.

**Zimny start daje 40% kierowców zamiast 46%.** Stałe C3 dobrano na planach z ciepłym startem (8 rund), więc obowiązują tylko z nim (ERRORS 29).

### C4b: nowe tło ciężkie z autobusami jako znaną częścią pomiaru (run 49657475020, D22)

Tło lekkie jak C4, macierz ciężka `a1c_c4_heavy` (62,6 tys./dobę, CV 36,0%), mieszkańcy ze stanu C3 berlin7 (ciepły start). Walidacja: `c4/walidacja_c4b`.

| wariant | GPR walid. lekkie | SMH walid. lekkie | ciężkie walid. razem | ciężkie walid. GPR | ciężkie walid. SMH | mapa 2018 |
|---|---|---|---|---|---|---|
| C4 | 29,8% (0,87) | 42,6% (0,76) | 30,0% (0,88) | 27,2% (0,85) | 52,5% (1,23) | 41,3% (0,81) |
| **C4b** | 29,9% (0,88) | 43,1% (0,77) | 30,0% (0,88) | 27,3% (0,85) | 47,2% (1,19) | 41,5% (0,81) |
| rozrzut 3 seedów planów | 0,3 pp | 1,4 pp | 0,8 pp | 0,8 pp | **8,4 pp** | 0,2 pp |

Udziały C4b: 47,0 / 46,5% kierowców (seedy 4711 / 1), pozostałe tryby jak w C4; 0 stuck.

- **C4b nie różni się od C4 ponad rozrzut.** Ciężkie SMH −5,3 pp, ale rozrzut seedów planów dla ciężkich SMH (n = 10) to 8,4 pp; tabela rozrzutu wyżej podawała tylko lekkie i ciężkie razem.
- Bramka D23 zaliczona jak w C4. C4b jest spójny metodycznie (autobusy liczone raz: z rozkładu, nie w macierzy), więc to kandydat na bazę do C5.
- Zastrzeżenie: rozrzut planów zmierzono na zimnym starcie (40% kierowców), a C4/C4b to ciepły start. Rozrzut służy tu jako przybliżenie.
