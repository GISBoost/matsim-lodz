# Wnioski z artykułów o innych modelach (2026-12-14)

Przeczytane: Berlin (Rakow i in. 2025), Aleksandria (Elgohary i in., preprint 2023), Île-de-France (Hörl, Balać 2021) i algorytm celów dodatkowych (Hörl, Axhausen 2021), oba bez końca dyskusji.
Z rozprawy Rakowa (2026, 215 str.): rozdz. 3 (kalibracja), 4 (wybór trybu, bez szczegółów estymacji), 5.1.4–5.1.5, 6.3.2 i 9 (model Berlina 7.0). Z Melbourne (2021): sekcje 3.1.2–5.
PDF, tekst `.md` i strony z rycinami: `data/raw/literatura/{,md,ryciny}` (poza gitem). Źródła: `docs/ZRODLA.md`.

## 1. Co zmieniamy teraz

| co robią | dlaczego działa | u nas |
|---|---|---|
| **Berlin 7.0: każda osoba ma własne, stałe upodobanie do trybu** (odchylenie stałej: auto 1,51, komunikacja 1,74, rower 0,88, pasażer 2,86) | bez tego wszyscy reagują jednakowo: +2 km/h dla roweru dawało +58% podróży rowerem, po zmianie +33% (badanie terenowe: +27%); lepsze udziały trybów wg odległości i odsetek osób używających trybu | wariant `berlin7` w C3 (D20), obok wariantu podstawowego |
| **Berlin 7.0: rower i pasażer mają osobny koszt czasu** (−1,309 i −4,443 na godzinę) | długie jazdy rowerem przestają być atrakcyjne | razem z powyższym; te wartości szacowano wspólnie |
| **Berlin: pasażer po sieci** | patrz D19 | zrobione |

Rakow podaje przykład Meksyku: stała roweru −6,07 sprawia, że rower jest opłacalny tylko na długich trasach, odwrotnie niż w życiu. U nas to samo: stała roweru −2,9, średnia podróż rowerem 5,1 km w C2 (EMP: 4,7 km średnio, mediana 3,0).

**Założenie:** odchylenia pochodzą z ankiety w Berlinie (SrV 2018). Polskiego oszacowania nie mamy. Dlatego liczymy oba warianty i porównujemy, zamiast od razu zmieniać bazę.

**Różnica wobec Berlina:** Rakow dodaje jeszcze stały błąd losowy każdej podróży i wybiera zawsze najlepszy plan. My zostawiamy wybór planu z prawdopodobieństwem (`ChangeExpBeta`), więc tego składnika nie dokładamy, żeby nie liczyć losowości dwa razy.

## 2. Co potwierdza, że robimy dobrze

| nasz krok | potwierdzenie |
|---|---|
| wzór na poprawianie stałych trybów | identyczny (Rakow, alg. 1); z korkami zbiega wolniej, krok 1,5 przyspiesza, krok 2 rozbiega (ryc. 3.4b). Nasz krok 1,5 jest w bezpiecznym zakresie tamtego przykładu |
| plany dnia z ankiety dopasowane do osób | tak samo w Île-de-France i Berlinie |
| wyłączenie zmiany celu w symulacji | tak samo wszędzie |

## 3. Co warto zrobić po C3–C5 (osobne decyzje)

| pomysł | źródło | po co | warunek |
|---|---|---|---|
| **cele dodatkowe wg odległości dla trybu i czasu podróży** (najpierw punkt w dobrej odległości, potem najbliższy pasujący sklep czy urząd) | Hörl, Axhausen 2021 | w A1c mamy 14% podróży do 1 km, w EMP 26%; metoda odtwarza rozkład odległości dla każdego trybu osobno | odległości z ankiety. EMP jest francuska, więc lepiej po otrzymaniu Łódzkiego Badania Ruchu |
| **miejsce pracy dobrane do odległości z planu osoby** | Hörl, Balać 2021, alg. 1 | krótki dojazd w planie nie dostaje odległej pracy | jw.; liczby ludzi między strefami zostają bez zmian |
| **udziały trybów dla grup** (wiek, praca) | Rakow, alg. 3 | szkoła i emeryci mają inny podział niż pracujący | podział trybów wg grup dla Łodzi |
| **udziały trybów wg odległości** | Rakow, alg. 4 | poprawia długie i krótkie podróże | autor ostrzega: najpierw usunąć przyczynę, bo korekta maskuje błąd |
| **kilka planów na osobę, wybór wg liczników** | Berlin | cele mieszkańców zgodne z ruchem | zużywa liczniki, które dziś służą do walidacji |
| **kara za autobus** (−0,164 na przejazd) | Berlin | autobusy w modelu nie stoją w korkach i są za atrakcyjne | pasażerowie wg linii z MPK |

## 4. Miary do raportów

- **SQV** (Friedrich i in. 2019): 0–1, zalecana w wytycznych niemieckich i szwajcarskich zamiast GEH. Berlin 7.0: 0,78 dla dobowych natężeń aut, R² 0,91. Dodana do `pipeline/walidacja_lodz.py`.
- Odsetek osób, które choć raz w ciągu dnia używają trybu. Same udziały podróży tego nie pokazują.
- Udziały trybów wg odległości: u nas wobec EMP, tylko jako podgląd.

## 5. Czego nie przenosimy

- **Dane Facebooka (Aleksandria):** kafle 2,5 km, bloki 8-godzinne, bez trybu i celu; liczbę podróży mnożą przez 2,27 (w kodzie 2,08, czyli 1/0,48 udziału użytkowników). Artykuł nie ma walidacji liczbowej, tylko porównanie wzrokowe z Google Maps. Nasze dane są lepsze.
- **Przepustowość × 0,8 (Paryż):** brak źródła dla Łodzi.
- **Stałe z Melbourne:** szacowane na czasach z Google, tylko dojazdy; kalibracja ręczna.

## Ryciny, które warto obejrzeć

Rozprawa Rakowa: 4.3 i 4.6 (reakcja na zmianę prędkości roweru przed zmianą i po niej), 9.9 (tryby wg odległości), 9.16 (natężenia). Hörl, Axhausen: ryc. 6 (odległości po przydziale wobec ankiety).
