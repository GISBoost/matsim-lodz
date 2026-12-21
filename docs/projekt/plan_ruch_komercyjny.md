# Plan: ruch komercyjny małej skali z generatora MATSim (propozycja, do akceptacji)

Stan: 2026-12-21. Powód: GUS Mobilność 2024 nie liczy przejazdów zawodowych (kurierzy, taksówki, przewóz rzeczy), dostawcze to ok. 9% lekkich w GPR, a tło heks–heks rozkłada ten ruch źle (D38c, `reports/D38/srodmiescie.md`).

## Cel

Dodać do modelu Łodzi agentów ruchu komercyjnego małej skali: obsługę klientów (serwisy, przedstawiciele) i dostawy. Cele mają być rozłożone wg zatrudnienia w sekcjach gospodarki i budynków, a nie po heksach. Tło lekkie zostaje dla tranzytu i ruchu przez granicę, a jego estymacja przechodzi na trasy z nowymi agentami.

## Narzędzie (sprawdzone w kodzie źródłowym na GitHubie, gałąź master)

- Contrib `org.matsim.contrib:small-scale-traffic-generation` (zależności: `application`, `freight`). W lokalnym `.m2` go nie ma; w `matsim/pom.xml` trzeba dodać zależność w wersji 2026.0. To, czy wersja 2026.0 istnieje w repozytorium Maven, sprawdzam w kroku 0.
- Krok A, `create-data-distribution-of-structure-data` (`prepare/CreateDataDistributionOfStructureData`): rozkłada dane strukturalne regionów (mieszkańcy, zatrudnieni wg grup: `Employee Primary Sector`, `Employee Construction`, `Employee Secondary Sector Rest`, `Employee Retail`, `Employee Traffic/Parcels`, `Employee Tertiary Sector Rest`) na budynki i landuse OSM w strefach. Opcje: `--regionsShapeFileName`, `--zoneShapeFileName`, `--buildingsShapeFileName`, `--landuseShapeFileName`, `--shapeCRS`, `--pathToInvestigationAreaData`, `--landuseConfiguration useOSMBuildingsAndLanduse`.
- Krok B, `generate-small-scale-commercial-traffic`: `--smallScaleCommercialTrafficType completeSmallScaleCommercialTraffic`, `--sample 0.1`, `--jspritIterations`, `--creationOption createNewCarrierFile`, `--zoneShapeFileName`, `--resistanceFactor` (domyślnie 0,005), `--network`. Wolumen = liczba w strefie (zatrudnieni wg grupy, mieszkańcy) × współczynnik generacji. Trasy objazdów planuje jsprit (carriers podzielone po 100 usług), a z planów przewoźników powstają plany agentów.

## Dane dla Łodzi

| Wejście | Źródło | Status |
|---|---|---|
| Regiony + dane strukturalne | gminy ŁOM i powiaty pozostałego obszaru; mieszkańcy NSP 2021 (mamy), pracujący wg sekcji PKD: BDL (pracujący wg sekcji, powiaty/gminy) | do pobrania z BDL, sekcje PKD trzeba zmapować na 6 grup generatora (tabela w configu, ZAŁOŻENIE) |
| Strefy | heksy 3 km Łodzi i gminy ŁOM (jak tło, `hex_zones.geojson`) albo rejony spisowe | wybór w kroku 1 |
| Budynki, landuse OSM | `scenarios/lodz/osm/features.gpkg`, `data/raw/osm/lodzkie-261015.osm.pbf` | mamy; kategorie `type`/`fclass` w formacie Geofabrik do odtworzenia |
| Sieć, typy pojazdów | sieć Łodzi; typy z `costsPerSecond` | mamy sieć, typy do dodania |

## Kroki i weryfikacja

0. **Spike (ok. 1 h):** build z contribem, test kontraktu na danych testowych contribu (`RunGenerateSmallScaleCommercialTrafficTest`), a potem jedna strefa Łodzi. Sprawdzić nazwy subpopulacji, tryb (car / freight) i pliki wyjściowe, bo w README ich nie ma.
1. **Dane strukturalne:** BDL pracujący wg sekcji, mapowanie na grupy, shapefile w EPSG:2180. Weryfikacja: suma zatrudnionych w Łodzi = BDL ± 1%, top-10 budynków z największą liczbą przypisanych zatrudnionych do obejrzenia (pułapka `building=no`).
2. **Generacja 10%:** krok A + krok B lokalnie (jsprit; czas nieznany, w spike na jednej strefie). Weryfikacja: przejazdy i pojazdokm na dobę wobec rzędu wielkości (dostawcze ok. 6–10% lekkich na liczniku, Berlin 11,6 mln pojazdokm na 3,7 mln mieszk.), top-10 stref startu.
3. **Włączenie do runu:** subpopulacja bez wyboru trybu (jak `stale_auto`), plany do `swap_background.py`, w `walidacja_lodz.py` i `background_od.py` jako agenci (nie tło). Tło przeszacowane na nobg z nowymi agentami.
4. **Run GHA 10% + walidacja:** porównanie z d37c na tych samych miarach (GEH<5, %RMSE GPR/SMH, klasy ulic Mapy 2018, Retkinia). Decyzja tylko na licznikach dopasowania / CV.

## Ryzyka

- **Stawki generacji są niemieckie** (IVV 2005, rozkłady objazdów KiD 2002). Przeniesienie na Łódź to ZAŁOŻENIE; w raporcie wariant ×0,5 i ×1,5 skali (`--sample`).
- **Licencja i wersja:** contrib z matsim-libs (GPL), zgodny z naszym projektem; wersja 2026.0 do sprawdzenia.
- **Czas jsprit** dla 10% Łodzi nieznany. Jeśli liczenie trwa > 30 min, puszczam je na GHA i pytam wcześniej.
- **Podwójne liczenie:** część dostawczych na licznikach jest już w tle lekkim (estymowanym do liczników). Tło trzeba przeszacować po dodaniu agentów, inaczej ruch zdubluje się na drogach zamiejskich.
- **Rozkład tras się nie zmieni:** generator dodaje popyt, ale nie zmieni koncentracji na arteriach (Retkinia, D38d). Dlatego test sygnalizacji to osobny krok, niezależny od tego planu.

## Pliki

`matsim/pom.xml` (zależność), nowy `pipeline/commercial_inputs.py` (dane strukturalne i shapefile), skrypt uruchomienia w `matsim/` lub workflow GHA, `swap_background.py` (prefiks agentów), `config/lodz.toml` (przełącznik, domyślnie off), raport `reports/D39/`.
