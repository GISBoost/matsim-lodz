# A1h: diagnoza tranzytu w estymacji tła (2026-12-17)

Cel: ustalić, skąd w a1g bierze się nadmiar na S14/S14c (91827) i niedobór na DK72, DK91, DW485. Wszystko lokalnie, na estymacji lekkich (lcv), bez runu MATSim.

## Krok 1: kordon

Prior grawitacyjny `w_o · w_d · exp(−tt/τ)` mnoży wagę strefy granicznej (GPR) przez dostępność celów (τ = 15 min). Przez strefy z gęstym zapleczem estymacja wpuszcza więc więcej ruchu, niż pokazuje GPR.

Wjazdy w a1g (estymacja) względem ½ SDRDR klasy na punkcie GPR strefy:

| strefa | wjazdy / ½ GPR |
|---|---|
| DW483 płd-zach | 1,92 |
| DW481 płd-zach | 1,33 |
| DW473;482 płd-zach | 1,29 |
| DW473 płd-zach | 1,25 |
| A1 płn, A2, S8 | 0,90–1,09 |
| DK91 płn-zach | 0,48 |
| DW469 płn-zach | 0,46 |
| DW703 płn-zach | 0,29 |

DK72 wsch (0,21) i DW705 (0,33) nie są błędem tła: tam GPR pokrywa już ruch populacji (dojeżdżający).

**Poprawka (D28, propozycja do akceptacji przy C5):** `background_od.py marg=border`. Po priorze i skali grup (NNLS) IPF wyrównuje wjazdy i wyjazdy każdej strefy granicznej do ½ SDRDR klasy minus natężenie populacji na linku strefy. Strefy na tym samym punkcie GPR dzielą jego natężenie. Gminy i heksy zostają bez ograniczeń. Domyślnie wyłączone (a1g bajt w bajt).

Wynik (lcv, dcost jak a1g, `output/a1h_od/`, ok. 1 min):

| %RMSE (FHWA), estymacja | a1g | a1h (marg) |
|---|---|---|
| CV na odłożonych licznikach dopasowania | 39,5 | 38,9 |
| liczniki dopasowania | 25,0 | 25,0 |
| walidacja, wszystkie (GPR + SMH) | 40,4 | 39,6 |
| walidacja, tylko GPR | 39,6 | 38,6 |

Zmieniają się tylko punkty na samym kordonie: DK91 91104 0,50 → 0,65, 91105 0,67 → 0,78, DW481 10019 1,81 → 1,46. **Uwaga:** te punkty walidacji (91104, 91105, 91822, 10112, 10019, 10064) już wcześniej wyznaczały wagi stref (I4), więc nie są niezależne od estymacji. Ich poprawa nie jest dowodem.

## Krok 2: pary równoległych dróg (główna przyczyna, otwarte)

Błędy wewnątrz obszaru po marginesach się nie zmieniają i układają się w pary korytarzy:

| przeładowany (model+tło / GPR) | niedociążony |
|---|---|
| S14/S14c 91827 1,66; DK71 łącznik S14–Pabianice 91881 1,94; DW482 Dobroń–Łask 10175 1,62 | DK71 przez Pabianice 91406 0,51; DW485 Pabianice 10033 0,35, 10138 0,61 |
| DK91y Emilia–S14/A2 91213 2,05; DW702 Zgierz–A2 10107 1,58 | DK72 Aleksandrów–Łódź 91716 0,55; DW710 10073 0,51; DW708 0,35–0,54 |

Ten sam obraz jest w runie a1g (S14/S14c to punkt, przez który a1g nie przeszło D23). Zarówno estymacja, jak i MATSim prowadzą ruch z płd. zachodu i z zachodu obwodnicą S14 zamiast przez Pabianice, Konstantynów i Aleksandrów. Przyczyną nie jest więc sposób estymacji, tylko czasy swobodne w sieci. Łódź używa współczynników prędkości z Kutna (A 0,95, C 0,60, D 0,70: `config/network.properties`), dopasowanych do dróg Kutna.

## Krok 3: czy pomiary są starsze niż S14? (uwaga użytkownika 2026-12-17)

Daty otwarcia (prasa i GDDKiA, `docs/ZRODLA.md`): obwodnica Pabianic (dziś S14 Lublinek–Pabianice Płn.) 2012, S14 Dobroń–Róża 2014, S14 Lublinek–Aleksandrów czerwiec 2022, S14 Aleksandrów–Emilia 7 lipca 2023 (ring domknięty), łącznik DK72 z węzłem Aleksandrów 6 lipca 2025.

| źródło | okres pomiaru | względem S14 |
|---|---|---|
| GPR 2025 | 2025 | po domknięciu ringu (łącznik DK72 w trakcie roku) |
| SMH 2022 (tab. 18 i tab. 3) | 10 maja – 3 czerwca 2022 | **przed** Lublinek–Aleksandrów i Aleksandrów–Emilia |
| mapa akustyczna 2018 | stan 2018 | **przed** |

Te same miejsca w GPR 2015 i 2025 (SDRR, wszystkie pojazdy; numery odcinków się zmieniły, dopasowanie po nazwie):

| odcinek | 2015 | 2025 |
|---|---|---|
| Aleksandrów Ł. – Łódź (Konstantynowska), 91716 w obu | 16 388 | 17 908 (+9%) |
| DK71 przejście przez Pabianice | 10 486 | 9 240 – 13 553 (3 odcinki) |
| Łódź – w. Pabianice Płn. (DK14, dziś S14 91827) | 16 846 | 31 046 (+84%) |
| S14 w. Pabianice Płn. – Dobroń | 15 886 | 22 104 (+39%) |

Wnioski:
- **GPR: hipoteza nie trzyma się.** Pomiar jest z 2025, ring działa. Ruch na S14 urósł, ale radialne DK72 i DK71 przez Pabianice nie straciły ruchu względem 2015. Model w a1g daje na 91827 43,6 tys. lekkich wobec 31,2 tys. w GPR 2025, więc przeładowuje S14 także względem stanu po domknięciu ringu. Wyjątek do sprawdzenia: łącznik DK72 (lipiec 2025) działał tylko przez część terminów pomiaru GPR, a sieć modelu (OSM 2026-10) go ma.
- **SMH 2022 na zachodzie Łodzi: hipoteza prawdopodobna.** Retkinia była objazdem między końcem S14 na Lublinku a Konstantynowem i Aleksandrowem. W maju 2022 PD26 (al. Wyszyńskiego) miał 3 165 ciężkich na dobę (model 86), PD18 (Retkińska) 1 952 (model 223). PD14 (Maratońska) jest na tej samej trasie. PD18, PD26 i PD27 (Kusocińskiego) są w zbiorze dopasowania, więc estymacja próbuje odtworzyć stan sprzed S14. Nie ma pomiaru tych ulic po 2022, więc spadku nie da się zmierzyć.
- **Mapa 2018: na sumie nie widać efektu.** Model / mapa: zachód (x < 529 km) 0,87, reszta miasta 0,85; ciężkie 0,75 wobec 0,69.

Następny krok: porównać czasy swobodne tras równoległych w sieci (DK71 przez Pabianice wobec S14, DK72 wobec S14) z niezależnym źródłem i sprawdzić, czy różnica tłumaczy podział GPR.

Skrypty diagnostyczne (porównanie kordonu i odcinków) są w notatkach sesji. Liczby pochodzą z `reports/L6_tlo/k2_od_a1g_lcv.json` i `output/a1h_od/k2_od_a1h_lcv.json`.
