# Przegląd literatury: kalibracja modelu MATSim Łodzi (sam samochód)

Data: 2026-12-10. Kontekst: model Łodzi na MATSim 2026.0, sam samochód, stałe cele, ChangeExpBeta 0,8 + ReRoute 0,2, 50 iteracji, sieć z OSM (SupersonicOsmNetworkReader), próbka 1% (`flowCapacityFactor = storageCapacityFactor = 0,01`). Objawy: ulice główne zaniżone (model/pomiar 0,47–0,70), ulice o SDR < 5 tys. zawyżone 1,7×, 62% czasu jazdy to opóźnienie.

**Statusy weryfikacji:**
- **pełny tekst**: otworzyłem i przeczytałem dokument (PDF, strona albo kod).
- **abstrakt**: sprawdziłem metadane i abstrakt (OpenAlex, Semantic Scholar), ale pełny tekst był niedostępny (403 albo paywall).
- **kod 2026.0**: sprawdziłem w repozytorium `matsim-org/matsim-libs` na tagu `2026.0` (commit z 2026-04-10).
- **niezweryfikowane**: dane z drugiej ręki (podaję, za kim), źródła nie otworzyłem.

Liczby oznaczone „obliczenie własne” policzyłem ze wzorów ze źródła. Nie są to wyniki badań.

---

## 1. Próbka 1% / 10% / 25% a natężenia, opóźnienia i wybór trasy

| # | Teza | Liczby i warunki badania | Źródło | Status |
|---|---|---|---|---|
| 1.1 | Od 25% próbki zachowane są wszystkie główne statystyki ruchu. W przedziale 10–25% część z nich jest niestabilna, a poniżej 10% wyniki mogą znacząco odbiegać od pełnej populacji. | Sioux Falls: 334 linki, 168 220 agentów (sklonowana populacja 84 110, żeby zwiększyć kongestię), sam samochód. Badane k od 1 do 0,01, po 10 powtórzeń z różnym seedem, 3000 iteracji (innowacja 1% agentów do it. 2700). Przepustowość przepływu × k, magazynowa × k^0,75 (stara reguła). | [B1] | pełny tekst |
| 1.2 | Pojedynczy run przy małej próbce może się mylić o 20% i więcej, nawet gdy nie jest odstający. | Średni czas podróży: obciążenie małe do k ≈ 0,25–0,30. Dla k ≤ 0,20 odchylenie standardowe wynosiło co najmniej 5%, a pojedynczy run odbiegał o ≥ 20%. Średnia z 10 powtórzeń zmniejszała to do ok. 10%. Natężenia: dobrze odwzorowane dla k > 0,2, w szczycie porannym odchylenie standardowe dochodzi do 10% od k = 0,20. | [B1] | pełny tekst |
| 1.3 | Wskaźnik V/C na linkach jest odporny, poza linkami z małym ruchem. | Dla linków z V/C > 0,1 rozrzut obciążenia wynosił ok. 5% aż do k = 0,05. Dla V/C ≤ 0,1 rośnie do ok. 15%. | [B1] | pełny tekst |
| 1.4 | Zalecenie: próbka 20% jest „bezpieczna”, a przy mniejszych trzeba robić wiele powtórzeń. | Autorzy: nigdy poniżej 10%, przy małych k co najmniej 10 powtórzeń. Pełny run 100% ma wariancję ok. 2%. | [B1] | pełny tekst |
| 1.5 | Rozkład czasów podróży pozostaje podobny dla k > 5%, a poniżej 5% się rozjeżdża. | Monachium, MATSim, k od 1% do 100%, różne liczby iteracji, dwie rozdzielczości sieci. Wg [B1]: przy k = 5% średni score ok. 5% wyższy niż przy 100%, czas runu rośnie liniowo z k, dolny próg wg autorów to 5% (oparty na średnich dobowych). | [B2], streszczenie w [B1] | abstrakt + niezweryfikowane (szczegóły za [B1]) |
| 1.6 | Przy 1% i 5% wyniki (score, czas podróży) odbiegają najbardziej. Sensowne wyniki wymagają co najmniej 10%. | Lausitz v2024.2, pełna populacja 100% to 305 200 agentów z nogą car, wybór trybu wyłączony, 500 iteracji. Próbki 1, 5, 10, 25, 50, 100%, po 10 losowań dla 1/5/10%. Warianty α = 1 i 0,75 oraz stuckTime 30 s albo skalowany. | [B3] | pełny tekst (rozszerzony abstrakt + slajdy) |
| 1.7 | Przy 1% mocno rośnie liczba wymuszonych przejazdów po stuckTime. Wyrównane czasy podróży mogą być efektem tego, że niski stuckTime maskuje kongestię. | 100%: ok. 40 tys. naruszeń stuckTime (ok. 1/8 agentów raz dziennie). 1%: 3× więcej przy α = 0,75 i ponad 4,5× więcej przy α = 1 (tyle, jakby połowa agentów utknęła raz dziennie). Wartości przeskalowane przez 1/próbka. | [B3] | pełny tekst |
| 1.8 | Ziarnistość przepływu: przy 0,01 link 900 poj./h przepuszcza 1 pojazd co 400 s. Następny pojazd czeka do 400 s, co daje „sztuczne” opóźnienia. | Podręcznik MATSim, §13.6 (*capacity accumulation*). Slajdy [B3]: 900 poj./h to 1 pojazd co 4 s przy 100%, co 40 s przy 10% i co 400 s przy 1%, a domyślny stuckTime to 30 s. Obliczenie własne dla domyślnych przepustowości OSM: 600 poj./h → 600 s, 800 → 450 s, 1500 → 240 s na pojazd próbki. | [B6] user guide §13.6, [B3] | pełny tekst |
| 1.9 | Przy 1% pojemność magazynowa miejskich linków spada poniżej 1 pojazdu. Link przyjmuje wtedy jeden pojazd próbki (= 100 rzeczywistych) i blokuje wjazd z góry. | Kod `QueueWithBuffer`: storage = długość × pasy / 7,5 m × storageCapFactor, minimum = przepływ na krok i freespeedTT × przepływ. Wjazd jest możliwy, gdy `usedStorage < storage`. Obliczenie własne: link jednopasowy ma storage ≥ 1 pojazd dopiero od 750 m przy 1%, 75 m przy 10% i 30 m przy 25%. | [C5] `QueueWithBuffer.java`, `NetworkImpl` (7,5 m) | kod 2026.0 (7,5 m: kod `main`) |
| 1.10 | MATSim 2026.0 wymusza storage = flow. Starej reguły k^0,75 nie da się ustawić w configu. | `GlobalConfigGroup.checkConsistency`: tolerancja 0, setter tolerancji tylko w Javie (`config.global().setRelativeToleranceForSampleSizeFactors`). Według [B3] α nie zmienia istotnie średnich czasów, za to zmienia liczbę wymuszonych przejazdów (1.7). | [C5], [B3] | kod 2026.0 + pełny tekst |
| 1.11 | Dynamikę ruchu przy próbkowaniu wyznacza głównie przepustowość przepływu, a nie pojemność przestrzenna. Poniżej 30% dynamika jest wyraźnie zaburzona. | Szwajcaria, 3,5 mln samochodów i 1,7 mln użytkowników TZ, 6105 symulacji, próbki 1–100%. Model kolejkowy własnej implementacji (równoległy), nie sam MATSim. Miara podobieństwa oparta na χ². | [B5] | abstrakt |
| 1.12 | Wybór trasy przy małej próbce: dane są niejednoznaczne. | [B1] (Sioux Falls): obciążenie długości tras < 1% aż do k = 0,05. Zhuge i in. (Baoding): przy 5% i 1% średnia długość podróży +30%, przy 10% vs 20% bez zmian, średnie V/C bez zmian. | [B1]; Zhuge i in. za [B1] | pełny tekst / niezweryfikowane (Zhuge) |
| 1.13 | Zmienność między powtórzeniami przy 10%: CV godzinnych natężeń na linkach do 10–20%. | Zurych, 30 powtórzeń scenariusza 10% (Horni i in. 2011). | za [B1] | niezweryfikowane |
| 1.14 | Praktyka VSP: 1% służy do testów, a kalibracja jest prowadzona na 10–25%. | Podręcznik: duży scenariusz najpierw testuj runem 1%, współczynniki = udział próbki (0,1 dla 10%), `countsScaleFactor` = 10 dla 10%. Kelheim jest kalibrowany na 25%, a README ostrzega, że wyniki 1% mogą odbiegać. Berlin v6.4/v7 to scenariusz 10% (dostępne też 3% i 1%), [N3] analizuje wersję 10%, a Cadyts jest liczony na populacji 25%. | [B6], [N6], [N5], [N2] | pełny tekst / kod |

**Minimalna próbka w źródłach:** 5% (Llorca i Moeckel, tylko średnie dobowe), 10% (Mersini i Ziemke), 20–25% (Ben-Dor i in.; nigdy < 10%), 30% (Saprykin i in., inny symulator). Żadne źródło nie zaleca 1% do wyników ani kalibracji.

---

## 2. Cadyts

| # | Teza | Liczby i warunki badania | Źródło | Status |
|---|---|---|---|---|
| 2.1 | Mechanizm: bayesowska kalibracja wyboru planów. Cadyts dodaje do score'u planu korektę z sumy członów po linkach z licznikiem i przedziałach czasu, przez które plan przechodzi. | Przy lekkiej kongestii i normalnym błędzie pomiaru korekta wynosi S_a(k) = (y_a(k) − q_a(k)) / σ²_a(k), gdzie y to pomiar, q to symulacja, σ² to wariancja pomiaru. Prawdopodobieństwo planu ∝ exp(score + Σ S_a(k)). Przedział czasu zwykle 1 h. Nowych planów Cadyts nie tworzy, zmienia tylko wybór spośród planów w pamięci. | [C3], [C1] | pełny tekst |
| 2.2 | Kalibrować można dowolny wymiar wyboru (trasa, godzina, tryb, lokalizacja). Prosty wzór zakłada stałe czasy przejazdu (przypisanie proporcjonalne), a w kongestii jest przybliżeniem. | Autorzy podają też wariant z linearyzacją dla stanu zatłoczonego (Appendix C). Zapis niezależny od symulatora. | [C1] | pełny tekst (preprint XII 2010) |
| 2.3 | Zurych, trasa + godzina wyjazdu + tryb: błąd odtworzenia liczników spadł o ok. 80%, a na licznikach walidacyjnych o 15–45%. | Próbka 10% (187 484 agentów), sieć 60 492 linki / 24 180 węzłów, 161 pętli indukcyjnych, liczniki godzinowe 06–20. 500 iteracji bez kalibracji + 500 z kalibracją. MWSE: > 100 (it. 500) → ok. 45 (it. 600) → ok. 20 (it. 1000). 10-krotna walidacja krzyżowa. Ok. 20 h na jednym węźle (10 GB RAM), narzut Cadyts < 9% czasu. Wariancja pomiaru σ² = 0,5 · max(y, 25²). | [C1] | pełny tekst (preprint) |
| 2.4 | Ten sam scenariusz Zurychu w wersji NETS: MRE w ciągu dnia spadło z < 30% do 10–15% (o połowę). | MWSE odtworzenia 103,6 → 20,9 (−80%), MWSE walidacji 103,6 → 75,1 (−28%). Narzut < 10%, wszystkie runy < 21 h na jednym węźle. Poza oknem kalibracji MRE wzrosło (Cadyts „przeciąga” agentów z innych godzin). | [C2] (wersja robocza VIII 2010) | pełny tekst wersji roboczej, metadane wersji NETS |
| 2.5 | Cadyts był stosowany do korekty samych tras samochodowych i TZ, a w Berlinie do wyboru planów dziennych i lokalizacji. | Berlin II: kilka planów na agenta z różnymi lokalizacjami dom/praca, Cadyts wybiera plany zgodne z licznikami, próbki 1% i 10%. Wybór planów pozostawał wiarygodny po wyłączeniu Cadyts (test stabilności). Open Berlin v6/v7: 5 planów z losowymi lokalizacjami na agenta, Cadyts na populacji 25%. | [C4], [N2] rozdz. 9.1.6 | pełny tekst |
| 2.6 | Liczniki dobowe: technicznie możliwe w `cadyts-integration` 2026.0, ale tylko jako 24 wpisy godzinowe w pliku counts. | `timeBinSize` (s) musi dzielić 86 400 i być wielokrotnością 3600, więc 86 400 jest dozwolone. `CadytsBuilderImpl` sumuje `timeBinSize/3600` kolejnych wpisów `volume` i dodaje pomiar typu `COUNT_VEH`. Licznik z jednym wpisem dobowym zostanie pominięty (warning „NOT adding measurement”). Wniosek własny z kodu, nietestowany: liczy się suma 24 wpisów, więc podział SDR na godziny może być dowolny. Przy przedziale dobowym Cadyts nie koryguje godzin wyjazdu, tylko wybór trasy lub planu. | [C5] `CadytsConfigGroup`, `CadytsBuilderImpl`, `SimResultsContainerImpl` | kod 2026.0 |
| 2.7 | Sam wybór trasy: działa, ale tylko w obrębie tras w pamięci agenta. Nie zmienia sum O-D i nie naprawia parametrów sieci, tylko przesuwa wybór tras korektą score'u. | Integracja: `install(new CadytsCarModule())`, do score'u dodany `CadytsScoring` z `setWeightOfCadytsCorrection(...)`, selektor `ChangeExpBeta` albo strategia `CadytsPlanChanger` (test `CadytsCarIT`). Grupa configu `cadytsCar`: `startTime`, `endTime`, `timeBinSize`, `calibratedLinks`, `minFlowStddevVehH`, `preparatoryIterations`, `freezeIteration`, `varianceScale`, `regressionInertia`. Wniosek własny: przy błędnych przepustowościach Cadyts dopasuje liczniki korektami bez fizycznego uzasadnienia, a efekt zniknie po wyłączeniu modułu. | [C5], [C3], [C4] | kod 2026.0 / wniosek |
| 2.8 | Współrzędne Maven dla MATSim 2026.0: `org.matsim.contrib:cadyts-integration:2026.0`. Katalog w repo to `contribs/cadytsIntegration`, ale artifactId ma myślnik. | Zależność przechodnia `cadyts:cadyts:1.1.0`. Oba artefakty są w `https://repo.matsim.org/repository/matsim/` (HTTP 200, 2026-12-10). W Maven Central go nie ma (404). Na `main` wersja to `2027.0-SNAPSHOT`. | [C5] `pom.xml` | kod 2026.0 |
| 2.9 | **Błąd w 2026.0:** walidacja wymaga `countsScaleFactor` = `flowCapacityFactor`, a Cadyts i porównanie liczników mnożą natężenia z symulacji przez `countsScaleFactor` (potrzebne 1/próbka). | `GlobalConfigGroup.checkConsistency` (2026.0) rzuca wyjątek, gdy ustawiony jest `counts.inputCountsFile` i `countsScaleFactor ≠ flowCapFactor`. `CadytsContext` → `SimResultsContainerImpl`: sim × `countsScaleFactor`. Poprawione w PR #5016 (scalone 2026-06-23), już po wydaniu 2026.0 (2026-04-10). Obejścia: przekazać liczniki w kodzie (`new CadytsCarModule(counts)`) z pustym `inputCountsFile` i `countsScaleFactor = 1/próbka`, ustawić tolerancję w Javie albo przejść na build z PR #5016. | [C5], PR #5016 | kod 2026.0 + PR |

---

## 3. Przepustowość i freespeed linków miejskich z OSM

| # | Teza | Liczby i warunki badania | Źródło | Status |
|---|---|---|---|---|
| 3.1 | Przepustowość ruchu na wlocie z sygnalizacją: c = s · g/C. | FHWA TSTM, wzór 3-2. Idealne natężenie nasycenia to zwykle 1900 pc/h/pas, obserwowane 1500–2000. Do planowania 1800 (2 s zieleni na pojazd). | [H1] | pełny tekst |
| 3.2 | Domyślne g/C w procedurze FHWA (HCM 2000, równ. 16-6): 0,45 dla arterii i 0,40 dla dróg zbiorczych. | s₀ = 1900 pc/h/pas, czynnik godziny szczytu 0,92 dla miasta, czynnik obszaru 0,991. Obliczenie własne przed korektami: 1900 × 0,45 = 855 i 1900 × 0,40 = 760 pc/h/pas. | [H2] | pełny tekst |
| 3.3 | Domyślne parametry OSM w MATSim 2026.0 (Supersonic `LinkProperties`, także konwerter SUMO). | Przepustowość na pas: motorway 2000, trunk 2000, primary 1500, secondary 800, tertiary 600, unclassified i residential 600, living_street 300. **Linki < 50 m dostają 2× przepustowość** (traktowane jak skrzyżowanie). Dla tagu maxspeed < 51 km/h prędkość × 0,9. Bez tagu linki ≤ 300 m (trunk–tertiary) mają prędkość interpolowaną od 10 km/h. | [N5] `LinkProperties.java` | kod 2026.0 |
| 3.4 | Open Berlin v6.2+: freespeed każdego linku z mikrosymulacji SUMO i modelu ML, osobno dla typu skrzyżowania (traffic_light, right_before_left, priority), dostrojony do czasów przejazdu z API. | 1000 losowych par O-D na region, API Google, TomTom, HERE i Mapbox, godziny 3:00 i 21:00. Najlepszy jeden współczynnik „miejski” dla linków ≤ 50 km/h: **0,72** (metropolia Berlin), **0,71** (miasto Lipsk, 600 tys.), **0,87** (wieś Kelheim). MAE odpowiednio 5,02 / 6,79 / 9,55 km/h. Modele dostrojone obniżają błąd o 30–60% (Berlin: 5,02 → 2,65 km/h). | [N1], [N2] rozdz. 7.2 | abstrakt [N1] + pełny tekst [N2] |
| 3.5 | Open Berlin v6/v7: przepustowość wlotów z sygnalizacją z SUMO. Pas dostaje maksimum po kierunkach skrętu, co według autora prawdopodobnie zawyża przepustowość skrzyżowań. | 2422 skrzyżowania z sygnalizacją w Berlinie, każdy wlot i skręt symulowany osobno, programy sygnalizacji z heurystyki SUMO (actuated). Lewoskręty mają wyraźnie niższą przepustowość (wykres, bez liczb w tekście). | [N2] rozdz. 7.3, 9.1.2 | pełny tekst |
| 3.6 | Granice przepustowości w `apply-network-params`: dolny próg zależy od typu skrzyżowania, górny to maksimum teoretyczne. | Q_max = 3600 · v / (1,2 · v + 7) poj./h/pas. Progi: traffic_light 0,4, right_before_left 0,6, priority 0,8 × Q_max. Obliczenie własne dla 50 km/h: Q_max ≈ 2113, więc minimum na wlocie z sygnalizacją ≈ 845 poj./h/pas. Berlin dodatkowo przelicza residential i living_street modelem HBS (próg 0,3, tylko obniżki). Prędkość: współczynnik w granicach 0,25–1,03. | [N5] `ApplyNetworkParams.java`, Makefile v6/v7.1.1 | kod 2026.0 / repo |
| 3.7 | Berlin v7.0: na linkach z licznikiem przepustowość ustawiana z pomiaru. | `link-capacity-from-measurements`: 1,3 × maks. natężenie godzinowe (PCE: car 1, truck 3,5), minimum 600. Linki z listy „niedoszacowanych” dostają 1,3² = 1,69×. Walidacja Open Berlin w [N2] rozdz. 9 na 400 licznikach (dobowe): nachylenie 0,95, R² 0,912, średnie SQV10k 0,779, godzinowe SQV1k 0,803 (6–20 h). | [N5] `LinkCapacityFromMeasurements.java`, CHANGELOG 7.0, [N2] rozdz. 9 | kod / pełny tekst |
| 3.8 | Rakow i in. 2021 (Düsseldorf): mediana przepustowości pasa na wlocie z sygnalizacją wynosi 1164 poj./h (maks. 1667). | 7333 skrzyżowania z sygnalizacją z OSM, w SUMO przez TraCI podawano do 2000 poj./h na pas, sygnalizacja adaptacyjna (wynik optymistyczny). Wartości > 1600 dotyczą głównie wlotów z pierwszeństwem na skrzyżowaniach z drogą niższej klasy. Przepustowość w MATSim zależna od kierunku skrętu, próbka 0,14. | [N4] | pełny tekst |
| 3.9 | Kelheim: sieć z SUMO z domyślnym współczynnikiem 0,9 dla linków < 51 km/h i przepustowością z `LinkProperties`, bez osobnego modelu sygnalizacji. | Makefile (master): tylko `network-from-sumo`, bez `apply-network-params`. Kalibracja na 25%. | [N6], [N5] | repo / kod |
| 3.10 | Sieć z OSM bez korekt jest za szybka w porównaniu z czasami z API nawet w nocy. | Melbourne Inner, 14 670 par O-D, Google Distance Matrix o 01:30. Bez korekt: obserwowany = 1,48 × symulowany + 195 s, MAPE 44,7%, RMSE 533 s. Po korekcie ręcznej MAPE 22,8%, po automatycznej 4,7% (RMSE 68 s). | [N7] | pełny tekst |
| 3.11 | Czy istnieje praca Rakow i Nagel o przepustowości skrzyżowań? Osobnego artykułu nie znalazłem. | Rakow i Nagel 2024 dotyczy freespeed ([N1]). Przepustowość skrzyżowań opisują Rakow i in. 2021 ([N4]) i rozprawa Rakowa, rozdz. 7.3 ([N2]). | [N1], [N2], [N4] | sprawdzone przez wyszukiwanie i bibliografie |
| 3.12 | Open Berlin 5.x: sieć zbudowana starym `OsmNetworkReader`. Parametrów prędkości i przepustowości dla ulic z sygnalizacją nie ustaliłem. | Kod 5.5.3 (`CreateNetworkAndKeepCountLinks`). | Ziemke, Kaddoura, Nagel 2019 (abstrakt), repo 5.5.3 | niezweryfikowane |

---

## 4. Zalecenia dla modelu Łodzi

Decyzje należą do Ciebie. Każde zalecenie kończy się testem, który rozstrzyga sprawę liczbami.

1. **Nie kalibruj na 1%. Kalibracja i wyniki na ≥ 10%, docelowo 25% (jak Kelheim), a 1% tylko do testów technicznych.**
   Uzasadnienie: żadne z czterech badań nie dopuszcza 1% do wyników (1.4–1.6, 1.11). Przy 1% w QSim działają dwa mechanizmy, które pasują do objawów. Pierwszy to przepływ: 1 pojazd próbki co 240–600 s na typowym linku miejskim (1.8). Drugi to pojemność: jednopasowe linki < 750 m mieszczą 1 pojazd próbki, więc kolejka od razu cofa się na link poprzedni (1.9). Do tego dochodzi kilkukrotnie więcej wymuszonych przejazdów po stuckTime (1.7). To hipoteza, nie diagnoza: 62% czasu w opóźnieniu i ReRoute 0,2 mogą spychać ruch z arterii z sygnalizacją na boczne ulice.
   Test: te same plany na 1% (≥ 5 losowań próbki) i 10% (2–3 losowania), na GHA. Porównaj udział opóźnienia, stosunek model/pomiar per klasa drogi i liczbę zdarzeń stuck. Jeśli przy 10% stosunek dla ulic głównych i bocznych zbliży się do 1, objaw jest artefaktem próbki. α = 0,75 w 2026.0 wymaga obejścia w Javie, a według [B3] i tak nie naprawia 1%.

2. **Zanim ruszysz popyt, porównaj przepustowość na pas w sieci Łodzi z wartościami referencyjnymi, per klasa drogi i typ wlotu.**
   Wartości referencyjne dla wlotu z sygnalizacją:
   - s · g/C: 760–855 pc/h/pas,
   - SUMO Düsseldorf: mediana 1164,
   - próg Berlin: ≥ 0,4 · Q_max ≈ 845 przy 50 km/h.

   Domyślne wartości Supersonic dają asymetrię: primary 1500, secondary 800, tertiary i residential 600, a linki < 50 m dostają 2× (3.3). Gęsta siatka krótkich linków bocznych może więc mieć wyższą przepustowość niż wloty arterii, zwłaszcza po obniżce `k` z D27 na wlotach z sygnalizacją (do sprawdzenia w `CreateNetwork.java` i logu `_wloty.csv`).
   Test: tabela przepustowości na pas (mediana, p10–p90) dla klas E i F × {sygnalizacja, podporządkowany, inne} oraz udział linków < 50 m z podwojoną przepustowością. Zmiana parametrów sieci to decyzja do `DECISIONS`.

3. **Freespeed: zostaw obecne współczynniki, dopóki punkt 1 nie jest rozstrzygnięty.**
   Współczynniki E 0,85 i F 0,55 pochodzą z dopasowania dla Kutna. VSP dla miasta podobnej wielkości (Lipsk) wyznaczył najlepszy jeden współczynnik 0,71 dla linków ≤ 50 km/h (3.4). E 0,85 faworyzuje arterie, więc ich niedoszacowania prędkość raczej nie tłumaczy.
   Jeśli zechcesz to sprawdzić, metoda z [N2] i [N7] to porównanie z czasami przejazdu w nocy dla par O-D. Przy danych TomTom obowiązuje Twoja reguła licencyjna (tylko agregaty, tylko na wyraźną decyzję).

4. **Cadyts dopiero jako ostatni krok, na ≥ 10%, z odłożonymi licznikami walidacyjnymi.**
   Cadyts przy samym wyborze trasy tylko przeważa trasy w pamięci (2.7). Przy złej próbce albo złych przepustowościach dopasuje liczniki korektami, które znikają po wyłączeniu modułu. W Zurychu odtworzenie liczników poprawiło się o ok. 80%, a niezależne liczniki tylko o 15–45% (2.3, 2.4).
   Konfiguracja przy SDR:
   - `timeBinSize = 86400` i liczniki jako 24 wpisy godzinowe (2.6),
   - obejście błędu `countsScaleFactor` w 2026.0 albo build z PR #5016 (2.9),
   - `org.matsim.contrib:cadyts-integration:2026.0` z repo.matsim.org (2.8).

   Test: odłóż losowo 20% liczników i raportuj MAPE, %RMSE (FHWA) i GEH lub SQV osobno dla liczników kalibracyjnych i walidacyjnych. Na końcu zrób run kontrolny z wyłączonym Cadyts (jak test stabilności w Berlinie II, 2.5).

5. **Różnice wariantów oceniaj względem rozrzutu losowania próbki, nie seeda MATSim.**
   Przy 10% CV godzinnych natężeń na linkach dochodzi do 10–20% (1.13), a pojedynczy run przy k ≤ 0,2 może odbiegać o ≥ 20% (1.2). [B1] zaleca ≥ 10 powtórzeń przy małych k. Przy 10% wystarczą 2–3 losowania próbki na wariant (jak w Kutnie: seedy planów).

---

## 5. Czego nie zweryfikowałem

- Pełnych tekstów [B2] (Llorca i Moeckel), [N1] (Rakow i Nagel 2024), [B5] (Saprykin i in.) i wersji wydawniczej [C2]. ScienceDirect i Springer zwracały 403 albo przekierowanie na logowanie. Liczby z [B2] pochodzą ze streszczenia w [B1].
- Pracy ABMTrans 2026 Ziemke i in. (Procedia CS 280, 977–984, wg TRID). Serwer TRID był niedostępny, wyników nie znam.
- HCM 6th ed. bezpośrednio (płatny). Wzór c = s · g/C i 1900 pc/h/pas są z publikacji FHWA [H1], [H2].
- Dokładnych wartości z wykresów (Fig. 32.1 w [B6], wykresy [B3]), bo nie da się ich odczytać z tekstu PDF.
- Działania Cadyts z przedziałem 86 400 s nie testowałem. Wniosek w 2.6 wynika tylko z lektury kodu.
- Opisu sieci Open Berlin 5.x (3.12).

---

## 6. Bibliografia

**Próbka**
- [B1] Ben-Dor, G., Ben-Elia, E., Benenson, I. (2021). Population downscaling in multi-agent transportation simulations: A review and case study. *Simulation Modelling Practice and Theory*, 108, 102233. https://doi.org/10.1016/j.simpat.2020.102233 (PDF: strona Tel Aviv University). Status: pełny tekst.
- [B2] Llorca, C., Moeckel, R. (2019). Effects of scaling down the population for agent-based traffic simulations. *Procedia Computer Science*, 151, 782–787. https://doi.org/10.1016/j.procs.2019.04.106. Status: abstrakt (OpenAlex, Semantic Scholar).
- [B3] Mersini, T.-M., Ziemke, T. (2025). Scaling traffic flow properties of MATSim to correctly cooperate for population downsampling. MATSim User Meeting 2025, rozszerzony abstrakt i slajdy (12.06.2025). https://matsim.org/conferences/mum2025/abstracts/MUM25_paper_30.pdf, https://matsim.org/conferences/mum2025/presentations/mersini.pdf. Status: pełny tekst.
- [B4] Ziemke, T. i in. (2026). Scaling MATSim traffic flow properties to properly account for population downsampling. *Procedia Computer Science*, 280, 977–984 (ABMTrans 2026). https://trid.trb.org/View/2710974. Status: niezweryfikowane.
- [B5] Saprykin, A., Chokani, N., Abhari, R. S. (2021). Uncertainties of sub-scaled supply and demand in agent-based mobility simulations with queuing traffic model. *Networks and Spatial Economics*, 21(2), 261–290. https://doi.org/10.1007/s11067-021-09516-x. Status: abstrakt.
- [B6] Horni, A., Nagel, K., Axhausen, K. W. (red.) (2016). *The Multi-Agent Transport Simulation MATSim*. London: Ubiquity Press. https://doi.org/10.5334/baw. Wersja „user guide” skompilowana 2026-08-25: https://matsim.org/files/book/partOne-latest.pdf (§2, §4.4.1, §11.4, §13.6). Status: pełny tekst.

**Cadyts**
- [C1] Flötteröd, G., Bierlaire, M., Nagel, K. (2011). Bayesian demand calibration for dynamic traffic simulations. *Transportation Science*, 45(4), 541–561. https://doi.org/10.1287/trsc.1100.0367. Preprint XII 2010: https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2008/08-19/FloeBierNage2010TS_dec2010.pdf. Status: pełny tekst preprintu.
- [C2] Flötteröd, G., Chen, Y., Nagel, K. (2012). Behavioral calibration and analysis of a large-scale travel microsimulation. *Networks and Spatial Economics*, 12(4), 481–502. https://doi.org/10.1007/s11067-011-9164-9. Wersja robocza VIII 2010: https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2010/10-07/20100801-submitted.pdf. Status: pełny tekst wersji roboczej, metadane wersji NETS.
- [C3] Nagel, K., Zilske, M., Flötteröd, G. (2016). CaDyTS: Calibration of Dynamic Traffic Simulations. W: [B6], s. 213–216. https://doi.org/10.5334/baw.32. Status: pełny tekst.
- [C4] Ziemke, D. (2016). Berlin II: CEMDAP-MATSim-Cadyts Scenario. W: [B6], rozdz. 54. https://doi.org/10.5334/baw.54. Status: pełny tekst.
- [C5] matsim-org/matsim-libs, tag `2026.0` (2026-04-10): `contribs/cadytsIntegration` (`pom.xml`, `CadytsConfigGroup`, `CadytsBuilderImpl`, `car/CadytsContext`, `car/CadytsCarModule`, `car/SimResultsContainerImpl`, test `CadytsCarIT`), `core/config/groups/GlobalConfigGroup.java`, `CountsConfigGroup.java`, `qnetsimengine/QueueWithBuffer.java`. PR #5016: https://github.com/matsim-org/matsim-libs/pull/5016. Status: kod.

**Sieć**
- [N1] Rakow, C., Nagel, K. (2024). Road network free flow speed estimation using microscopic simulation and point-to-point travel times. *Procedia Computer Science*, 238, 698–705. https://doi.org/10.1016/j.procs.2024.06.080. Status: abstrakt.
- [N2] Rakow, C. (2026). *From data to simulation: advanced methods for agent-based transport modeling and mode choice calibration*. Rozprawa doktorska, TU Berlin. https://doi.org/10.14279/depositonce-25155 (rozdz. 7.2, 7.3, 9). Status: pełny tekst.
- [N3] Rakow, C., Kreuschner, M., Nagel, K. (2025). Advancing the MATSim Open Berlin Scenario: Improvements in transport scenario generation and calibration methods. *Transportation Research Procedia*, 86, 732–739. https://doi.org/10.1016/j.trpro.2025.04.091. Preprint: https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2024/24-22/RakowEtAl_MATSimBerlinEWGT.pdf. Status: pełny tekst preprintu.
- [N4] Rakow, C., Kaddoura, I., Lu, C., Nippold, R., Wagner, P. (2021). Investigation of the system-wide effects of intelligent infrastructure concepts with microscopic and mesoscopic traffic simulation. 27th ITS World Congress, Hamburg, paper 891. https://elib.dlr.de/144810/. Status: pełny tekst.
- [N5] matsim-scenarios/matsim-berlin: `Makefile` (`release/v6`, `v7.1.1`), `CHANGELOG.md`, `src/main/java/org/matsim/prepare/network/LinkCapacityFromMeasurements.java` (https://github.com/matsim-scenarios/matsim-berlin). matsim-libs 2026.0: `contribs/application/.../prepare/network/params/ApplyNetworkParams.java`, `NetworkParamsOpt.java`, `contribs/osm/.../networkReader/LinkProperties.java`, `contribs/sumo/.../SumoNetworkConverter.java`, `CreateNetworkFromSumo.java`. Status: kod.
- [N6] matsim-scenarios/matsim-kelheim (master): `Makefile`, `README.md`, `PrepareNetwork.java`. https://github.com/matsim-scenarios/matsim-kelheim. Status: kod.
- [N7] Tiwari, S., Lu, C., Jafari, A. (2024). Network free flow speed calibration in MATSim with Google API data: A Melbourne study. Australasian Transport Research Forum 2024, Melbourne. https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2024/24-26/TiwariLuJafari2024_NetworkCalibration.pdf. Status: pełny tekst.
- Ziemke, D., Kaddoura, I., Nagel, K. (2019). The MATSim Open Berlin Scenario. *Procedia Computer Science*, 151, 870–877. https://doi.org/10.1016/j.procs.2019.04.120. Status: abstrakt.

**HCM i sygnalizacja**
- [H1] Federal Highway Administration. *Traffic Signal Timing Manual*, rozdz. 3 „Operational and Safety Analysis” (FHWA-HOP-08-024, strona archiwalna). https://ops.fhwa.dot.gov/publications/fhwahop08024/chapter3.htm. Status: pełny tekst.
- [H2] Federal Highway Administration. *HPMS Field Manual*, Appendix N: Procedures for Estimating Highway Capacity (aktualizacja 10/12/2022). https://www.fhwa.dot.gov/ohim/hpmsmanl/appn5.cfm. Status: pełny tekst.
- [H3] Transportation Research Board (2016). *Highway Capacity Manual*, 6th ed. Status: niezweryfikowane bezpośrednio (cytowane w [N2] i [H2]).
