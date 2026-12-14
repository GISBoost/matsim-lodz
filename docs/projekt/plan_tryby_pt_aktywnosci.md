# Plan: wybór trybu, komunikacja publiczna i pełne aktywności

Data: 2026-12-12. Stan: **przyjęty przez użytkownika 2026-12-12, A0–A2 w toku.** Dopasowania natężeń wstrzymane (użytkownik, 2026-12-12: „narazie nie rób dalszych dopasowań”).
Źródła: [ZRODLA.md](../ZRODLA.md); wcześniejszy research Kutna: `../matsim-kutno/docs/research/` (`G4_tryby.md`, `G_aktywnosci_dodatkowe.md`, `G_szkola_4B_plan.md`, `sump_lodzkie.md`).

## 1. Skąd startujemy

| element | dziś | brakuje |
|---|---|---|
| Osoby | agentami są tylko kierowcy auta (udział 0,65 dla pracy, 0,424 dla reszty) | pozostałych mieszkańców, w tym dzieci i osób bez auta |
| Aktywności | praca oraz osobne wyjścia: zakupy, usługi, podwożenie, rekreacja, zdrowie, odwiedziny | szkoły, uczelni i łańcuchów (praca → zakupy → dom) |
| Tryby | tylko auto | pasażer, komunikacja, rower, pieszo |
| Komunikacja | rozkład ZDiT zaimportowany i przetestowany (129 linii, 10 235 kursów), bez pasażerów | kolei, autobusów spoza ZDiT |
| Populacja Łodzi | 670 532 osoby z wiekiem, płcią, pracą, prawem jazdy i dostępem do auta | gotowa do użycia |
| Scoring | diagnostyczny, aktywności bez użyteczności | pełna funkcja użyteczności |

**Bilans, który ustawia oczekiwania** (GUS łódzkie 1,84 podróży/os., 637 tys. mieszkańców 6+):

- Mieszkańcy Łodzi robią ok. **1,18 mln podróży na dobę**.
- W modelu jeżdżą już autem ok. **527 tys. razy na dobę**, czyli 45% tej liczby (wykres: [podzial_zadan.md](../../reports/podzial_zadan/podzial_zadan.md)). To mniej więcej tyle, ile wynika z udziału kierowców (42–48%).
- **Nowe aktywności dodadzą więc głównie podróże bez auta.** Nie zamkną same luki na ulicach jednopasowych. Zmienią za to miejsce i godzinę przejazdów i pozwolą liczyć scenariusze komunikacji.
- Tło lekkie ma 445 tys. podróży/dobę, z tego 301 tys. wewnątrz ŁOM. Zastępuje ono mieszkańców pozostałych gmin, ruch dostawczy i służbowy oraz błędy popytu.

## 2. Dane

| potrzeba | źródło | stan | ograniczenie |
|---|---|---|---|
| liczba podróży, pary celów, czasy | GUS Mobilność 2024, tabl. 4, 8–11 | jest | województwo, bez wieku i godzin |
| podział zadań, cele | badanie dzienniczkowe Łodzi 2021, n = 6 118 (MGR 31(1), tab. 1 i 3) | jest, tabele odczytane z obrazu | COVID, zaniżona ruchliwość (1,37) |
| dzienniczki z godzinami i łańcuchami | EMP 2019 (Francja): 13,8 tys. osób, ok. 43,8 tys. podróży, Licence Ouverte 2.0 | pobrane | ruchliwość 3,4 (miasta 200 tys.–2 mln) i 38% osób z dwiema podróżami wobec 1,84 i 70,6% w łódzkim: **tylko po przeważeniu** |
| godziny wyjazdu | GBR Gdańsk 2022, rys. 46 | jest | Gdańsk |
| szkoły z liczbą uczniów | wykaz SIO 30.09.2025 (CC BY 4.0) | pobrane; Łódź: SP 153 / 49,3 tys., LO 66 / 22,4 tys., technika 31 / 10,4 tys. | adresy wymagają geokodowania |
| studenci | BDL (uczelnie, poziom gminy) | do pobrania | brak miejsca zamieszkania |
| rozkład miejski | GTFS ZDiT 2026-12-08 (easy-GTFS-RT) | jest | licencja do potwierdzenia przez użytkownika |
| kolej (ŁKA, Polregio) | feed M. Kuranowskiego | do odświeżenia | ważny ok. miesiąca; warunki PLK |
| realne czasy przejazdu komunikacją | zrealizowany GTFS z easy-GTFS-RT | jest, własne dane | pokrycie do sprawdzenia |
| pasażerowie komunikacji | 182,4 mln w 2024 i 189,6 mln w 2025 (raporty miasta, z liczby sprzedanych biletów; raport 2025 ma błędną jednostkę „tys.”); inny szacunek miasta: ok. 150 mln przejazdów w 2024 | jest | szacunek, bez podziału na linie i przystanki |
| wartość czasu | Niebieska Księga 2023: 2026 r. dojazdy 58,07, inne 51,67 zł/h (ceny 2021) | pobrane | do ekonomicznej oceny projektów, nie z badania wyboru w Łodzi |
| ceny biletów, parkowania, paliwa | uchwały i cenniki miasta | **do zebrania w A3** | |
| **Łódzkie Badanie Ruchu** | Via Vistula dla UMŁ: start X 2026, ankiety domowe ok. 9 tys. osób (Łódź + 15 gmin), kamery w ponad 360 punktach, potoki w pojazdach | w realizacji, 18 miesięcy | prasa podaje wyniki w 2027; 18 miesięcy od startu to wiosna 2028 |

**Sprzeczność do rozstrzygnięcia: udział komunikacji publicznej.** Badanie 2021 daje ok. 16%. Liczba pasażerów oznacza 500–610 tys. wsiadań w dniu roboczym, co przy 1,3 wsiadania na podróż i 85% mieszkańców wśród pasażerów (ZAŁOŻENIA, także dzielnik 300 dni) daje **28–34%** podróży. SUMP ŁOM podaje 47,1% podróży zrównoważonych razem. **Wycofane 2026-12-14 (uwaga użytkownika, ERRORS 23):** nie wiadomo, czy liczba miasta to bilety, podróże czy wsiadania, więc przedziałów 500–610 tys. i 28–34% nie używamy.

**Uzupełnienie 2026-12-13:** w podpróbie Łodzi z pilotażu GUS 2015 (429 osób 16+) komunikacja ma 41,7%, w 2013 r. 45,5% ([tabela badań](../../reports/podzial_zadan/podzial_zadan.md)). Cel S2 (20%) leży między badaniami z 2015 i 2021.

| podział docelowy | kierowca | pasażer | komunikacja | pieszo | rower | podstawa |
|---|---|---|---|---|---|---|
| **S2 (obowiązuje, D16)** | 46 | 12 | 20 | 16 | 6 | decyzja użytkownika 2026-12-13; podział auta i pieszo = ZAŁOŻENIE |
| S (poprzedni) | 42 | 11 | 25 | 18 | 4 | 47,1% zrównoważonych (SUMP); podział w środku = ZAŁOŻENIE między GUS a liczbą pasażerów |
| B2021 (wariant) | 66 | 6 | 16 | 11 | 1 | badanie 2021, tab. 3, zaokrąglone |
| GUS (odrzucony, D16) | 48 | 12 | 10 | 21 | 5 | GUS tabl. 13, województwo, znormalizować do 100% |

## 3. Rozwiązania techniczne

| temat | wybór | dlaczego | alternatywa |
|---|---|---|---|
| plany dnia | dzienniczki EMP przeważone (IPF) do tablic GUS 4, 8, 9, 10; losowanie wg wieku, płci i pracy | zachowuje spójne łańcuchy i godziny, a liczby są polskie | generator wprost z tablic GUS: prostszy, ale godziny i czasy pobytu niezależne od siebie |
| cele | praca: jak dziś; szkoła: najbliższa SP, ponadpodstawowe wg liczby uczniów; zakupy: sklepy OSM; reszta BDOT; odległość wg rozkładu czasu podróży (GUS tabl. 11) | wykorzystuje istniejący kod | eqasim: duża przebudowa |
| wybór trybu | `SubtourModeChoice` (jest w jarze), `carAvail`, tryby łańcuchowe car i bike | wzorzec MATSim Open Berlin 6.3 | `InformedModeChoice` (też w jarze), gdy zbieżność będzie za wolna |
| trasowanie | SwissRailRaptor | jest w jarze, standard | |
| komunikacja w sieci | osobna pseudo-sieć: rozkład stały, bez korków | gotowe i stabilne | autobusy na jezdni (pt2matsim, nowa zależność), dopiero gdy scenariusz tego wymaga |
| rower, pieszo, pasażer | teleportowane; pieszo i rower ze współczynnikiem 1,25 / 1,35 (pomiar w Kutnie, do powtórzenia dla Łodzi) | brak wpływu na jezdnie | rower sieciowy później |
| kalibracja stałych (ASC) | `matsim-tools` (`ASCCalibrator`, wzór logarytmiczny jak w Berlinie) | gotowe narzędzie, GPLv3 | ręcznie |
| dopasowanie do liczników, później | indywidualna stała auta z liczników (Diba i Balać 2026: GEH ≤ 5 z 73,5 na 84,4%) | zmienia, kto jedzie autem, bez przesuwania celów; zastąpiłoby część tła | Cadyts (odrzucony, D14) |

**Punkt startowy scoringu:** `performing` 6,88 i koszty czasu podróży 0 jak w Berlinie 6.3. `marginalUtilityOfMoney` = 6,88 / 55 zł/h ≈ 0,125 na zł (ZAŁOŻENIE, średnia wartości czasu z Niebieskiej Księgi). Stałe startowe z Berlina: auto −0,53, pasażer −1,24, komunikacja +0,40, rower −1,35, pieszo 0. Wszystkie zostaną skalibrowane.

## 4. Etapy

Każdy etap: opcja w configu (`off` odtwarza bazę bajt w bajt), test skryptem, raport, wpis w PROGRESS, commit.

| etap | co robimy | pliki | kryterium zaliczenia | nakład |
|---|---|---|---|---|
| **A0 spike** | obecne plany + sieć z komunikacją + 5 trybów, 2 iteracje na 1% i 10%; pomiar czasu i RAM; sprawdzenie skali pojemności pojazdów przy 10% | `scenarios/lodz_modes/config_test.xml` | 0 błędów, pasażerowie wsiadają, 50 iteracji mieści się w limicie GHA (6 h, 16 GB) | 1 sesja |
| **A1 plany dnia** | wszyscy mieszkańcy Łodzi, 10%; przeważone dzienniczki; szkoła i uczelnia; łańcuchy; pasażerowie i dzieci bez auta | `pipeline/day_plans.py`, `pipeline/szkoly.py`, rozszerzenie `validate_plans.py` | ruchliwość 1,84 ± 2%, osoby bez podróży 26,7% ± 1 pp, pary celów GUS ± 1 pp, uczniowie na szkołę r > 0,9, sha256 powtarzalny | 2–3 sesje |
| **A2 komunikacja** | kolej do rozkładu, dojście pieszo, przesiadki; porównanie czasów z rozkładu i zrealizowanego GTFS | `pipeline/build_lodz_pt.sh`, `pipeline/pt_czasy.py` | 30 par punktów: czas modelu w ±20% planera (easy-OTP lub easy-R5), każda linia ma kursy jak w GTFS | 1–2 sesje |
| **A3 wybór trybu** | scoring w zł, ceny, `SubtourModeChoice`, `carAvail`; tło i ciężarówki tylko zmieniają trasę | `scenarios/lodz_modes/config_10pct.xml`, workflow `modes.yml` | brak aut u osób `never`, auto i rower wracają do domu, udziały stabilne w ostatnich 10 iteracjach | 1–2 sesje |
| **A4 stałe ASC** | 5–8 runów × 50 iteracji do podziału S2 (D16; wcześniej S); seedy 4711 i 1 | `pipeline/asc.py` | każdy tryb ± 1 pp; kontrola bez dopasowania: podział wg odległości i celu; wsiadania tylko informacyjnie (ERRORS 23) | 1 sesja + noc na GHA |
| **A5 tło** | nowa estymacja tła na nowym popycie (to dopasowanie: **dopiero za osobną zgodą**) | istniejący `background_od.py` | walidacja nie gorsza niż N1 ponad rozrzut seedów | 1 sesja + GHA |
| **A6 nowa baza** | walidacja: natężenia, screenlines, pasażerowie, czasy; decyzja o przełączeniu | raport końcowy | decyzja użytkownika | 1 sesja |
| **A7 dane z badania** | wymiana dzienniczków EMP i podziału S2 na Łódzkie Badanie Ruchu | te same skrypty, inne wejście | jak A1 i A4 | gdy dane będą dostępne |

Kolejność: A0 → A1 i A2 (niezależne) → A3 → A4 → A5 → A6. Pierwszy wynik z podziałem zadań jest po A4.

**Do czasu A5** natężeń aut z wariantu z trybami nie porównujemy z pomiarami: tło było estymowane pod stary popyt.

## 5. Zakres

- **W zakresie:** mieszkańcy Łodzi jako pełna populacja. Przyjeżdżający i wyjeżdżający zostają przy aucie jak dziś.
- **Później:** mieszkańcy pozostałych gmin ŁOM (ok. 380 tys. osób; wymaga autobusów gminnych, których GTFS nie mamy), korki dla autobusów, parkowanie, hulajnogi, weekend.

## 6. Ryzyka

| ryzyko | skutek | co robimy |
|---|---|---|
| nieznany udział komunikacji (16–34%) | złe stałe ASC, błędne scenariusze | dwa podziały docelowe, kontrola liczbą wsiadań dopiero z pomiaru w pojazdach, wyniki scenariuszy podawane dla obu |
| francuskie wzorce dnia | obce godziny (np. przerwa na obiad w domu) | przeważenie do GUS, godziny wyjazdu porównane z GBR 2022 |
| czas i pamięć: 123 tys. agentów przy 10% zamiast 81 tys., plus 10 tys. kursów | run dłuższy niż 6 h | A0 mierzy to najpierw; awaryjnie mniej iteracji z ciepłym startem |
| 50 iteracji to mało dla wyboru trybu (Berlin używa więcej) | niezbieżne udziały | start od sensownych trybów, kolejne runy z planów poprzedniego, `InformedModeChoice` |
| stałe ASC ukryją błędy czasów | dobry podział z błędnych powodów | podział wg odległości i celu jako kontrola niezależna |

## 7. Decyzje do podjęcia

1. Zakres populacji: sama Łódź (rekomendacja) czy od razu cały ŁOM.
2. Plany dnia: przeważone dzienniczki EMP (rekomendacja) czy prosty generator z tablic GUS.
3. Podział docelowy: rozstrzygnięte, S2 (D16).
4. Komunikacja na pseudo-sieci bez korków w pierwszej wersji (rekomendacja).
5. Czy użytkownik zwróci się do UMŁ / ZDiT o: zagregowane wyniki ankiet Łódzkiego Badania Ruchu, liczbę wsiadań na linię lub przystanek, licencję GTFS.

Po akceptacji: wpisy w DECISIONS (kolejne wolne numery; D15 zajęte przez rundę 4).

## 8. Czego nie sprawdzono

- Żaden run z komunikacją i wyborem trybu na pełnym popycie nie był uruchomiony; nakłady i czasy to szacunki.
- Nie odczytano SWZ Łódzkiego Badania Ruchu (metoda ankiety, zasady udostępniania danych).
- Nie zebrano cen biletów ani parkowania, nie sprawdzono licencji GTFS ZDiT ani feedu kolejowego.
- Liczba pasażerów pochodzi z szacunku opartego na biletach; metody miasta nie znamy.
