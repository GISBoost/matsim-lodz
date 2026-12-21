# D38b: dlaczego za mało ruchu na ulicach śródmieścia (2026-12-21, run d37c)

Pytanie użytkownika: dlaczego model ma za mało ruchu na ulicach miejskich (Mapa 2018: północ śródmieścia i Bałuty 0,72, wschód śródmieścia 0,74, Widzew 0,63; SMH: Retkinia PD18 0,26, PD26 0,35, PD27 0,33).
Skrypty poza repo: `output/d33/city38.py` (odcinki wg klas), `bad.py`, `bad_web.py` (mapy błędów).

## Co wykluczone

| Sprawdzenie | Wynik | Wniosek |
|---|---|---|
| Przekroje kontrolne (`screenlines.py`) | granica miasta −1,4%, kordon centrum (r 2,5 km) −9,6%, przekroje N-S −6,6%, E-W +0,9% | wjazd do miasta jest w porządku, brakuje głównie ruchu wewnątrz |
| Korki spychają ruch z tras | długość trasy w symulacji / trasa przy pustej sieci: mediana 0,998, > 1,2 tylko 4% (1 429 podróży mieszkańców autem) | trasy to praktycznie najkrótsze trasy swobodne |
| Ruch ucieka na ulice osiedlowe | residential = 7% pojazdokm w mieście (60% długości sieci) | nie |
| Ruch tylko przesunięty na ulice obok | suma w promieniu 1 km wokół odcinków < 0,5: mediana 0,78 (500 m: 0,68) | brakuje ruchu w całej okolicy, nie tylko na jednej ulicy |
| Za mało podróży mieszkańców | model 1,15 mln podróży/dobę wobec GUS 1,18 mln; kierowcy 45,1% wobec celu 46% | popyt mieszkańców zgodny z GUS |
| Przepustowość ulic miejskich | testowana w L8 (SPSA 814/1044/1074 poj./h/pas), bez poprawy (D14) | nie wracam |

## Gdzie jest niedobór (Mapa 2018, 2 910 odcinków w Łodzi)

| Klasa OSM | Odcinki | Suma model / mapa | Mediana | Odcinki < 0,5 | Udział tła na odcinku |
|---|---|---|---|---|---|
| motorway | 39 | 0,95 | 0,98 | 0% | 88% |
| primary | 645 | 0,97 | 0,92 | 2% | 26% |
| secondary | 861 | 0,88 | 0,82 | 10% | 16% |
| tertiary | 1 330 | 0,71 | 0,70 | 28% | 14% |

Niedobór dotyczy ulic zbiorczych (tertiary, secondary), a nie arterii. Wszystkie ulice miejskie mają w sieci tę samą prędkość swobodną (42,5 km/h), więc nie chodzi o prędkość.

## Najbardziej prawdopodobna przyczyna: brak ruchu wewnętrznego spoza ankiety GUS

Popyt w mieście to mieszkańcy (ankieta GUS) i dojeżdżający do pracy. Brakuje ruchu, którego ankieta gospodarstw domowych nie obejmuje: dostawczych, kurierów, taksówek, serwisów, jazd służbowych. Ten ruch miało pokrywać tło w grupie „Łódź heks–heks” (D6).

**Od d35b estymacja tła zeruje tę grupę.** Skala grup z NNLS (`background_od.py prior=all`):

| Macierz | gminy ŁOM | Łódź heks–heks | Przejazdy heks–heks/dobę |
|---|---|---|---|
| d33b | 57 | 29,9 | 14 147 |
| d35a | 130 | 1,6 | 518 |
| d35c, d35d | 204, 267 | 62,9, 40,5 | 13 042, 8 396 |
| d35b (baza D35), d36g, d37b, d37c | 575–1 009 | **0** | **0** |
| d37t30, d37tinf (warianty CV) | 814, 226 | 30,5, 20,5 | > 0 |

NNLS dopasowuje skale grup na 83 licznikach dopasowania, w większości poza miastem. Grupy „gminy ŁOM” i „heks–heks” obciążają podobne liczniki. NNLS wybiera jedną z nich: skala ŁOM rośnie do ×1000 i ta grupa zastępuje ruch wewnątrz miasta. Jej przejazdy jadą jednak arteriami do i z granicy, a nie ulicami zbiorczymi między dzielnicami. To pasuje do tabeli wyżej: arterie około 0,95, a ulice zbiorcze 0,71.

Ruch wewnątrz miasta spoza ankiety to w miastach zwykle co najmniej kilkanaście procent ruchu lekkiego. To ZAŁOŻENIE: udziału dla Łodzi nie mam, a źródło trzeba znaleźć przed testem.

## Inne czynniki (słabsze)

- **Mapa 2018 nie jest pomiarem**: pomiary są w ok. 155 miejscach, reszta odcinków dostała wartości ulic przyległych i z poprzedniej mapy (`docs/research/mapa_akustyczna_2018.md`). Do tego stan sprzed S14, kiedy więcej tranzytu szło przez miasto. Mierzalne punkty SMH 2022 też są jednak niskie: dopasowanie 0,88 średnio, walidacja mediana 0,82.
- **Al. Kościuszki**: model 7–12 tys./dobę na odcinkach, tab. 3 SMH 33,5 tys. Kamera (niedziela, 15 min) widziała 36% wjazdów z północnego wlotu, model 4%. Ta ulica ma niedobór niezależnie od źródła danych.
- **Sieć wydłuża drogę**: trasa jest 1,49 raza dłuższa niż linia prosta (mediana), a funkcja odległości celów zakłada 1,35. Wpływa to na długość podróży, nie na niedobór na ulicach.

## Propozycja testu (do decyzji)

1. W `background_od.py` dać grupie heks–heks dolne ograniczenie skali, zamiast pozwalać NNLS ją zerować. Opcja nowa, domyślnie bez zmian. Wybór wartości walidacją krzyżową na licznikach dopasowania (jak τ), bez patrzenia na walidację.
2. Sprawdzić `od_warnings.py` i run GHA 10%. Ocenić klasy ulic na Mapie 2018 i punkty SMH.
3. Koszt: ok. 1 godz. (estymacje po 1 min lokalnie, run 40 min na GHA).

## Test: dolne ograniczenie ruchu heks–heks (D38c, 2026-12-21)

Opcja `background_od.py hexmin=a,b,...`: najmniejsza liczba przejazdów heks–heks na dobę (dolne ograniczenie skali grupy w NNLS, `lsq_linear`), wybór CV jak `trk`. Bez opcji macierz jest identyczna z d37c (sha256 sprawdzony).

**Walidacja krzyżowa (5 foldów, bloki 15 km, trasy z runu d37c, τ 7, trk 0,001), %RMSE na odłożonych licznikach:**

| hexmin, przejazdy/dobę | 0 | 25 tys. | 50 tys. | 100 tys. | 200 tys. | 400 tys. |
|---|---|---|---|---|---|---|
| wszystkie liczniki dopasowania | **32,9** | 33,5 | 34,3 | 36,4 | 42,4 | 58,3 |
| tylko SMH (miasto, diagnoza) | **42,8** | 44,0 | 45,5 | 49,6 | 60,3 | — |
| tylko GPR | 24,5 | 24,5 | 24,5 | 24,7 | 25,4 | — |

CV wybiera 0: ruch między heksami pogarsza odłożone liczniki w mieście.

**Run diagnostyczny d38h** (hexmin 50 tys., poza tym jak d37c; run GHA 50772528568; nie jest kandydatem na bazę):

| | d37c | d38h |
|---|---|---|
| GEH<5 GPR walidacja / dopasowanie | 19 / 33 | 19 / 30 |
| SMH %RMSE dopasowanie / walidacja | 39,1 / 42,7 | 40,8 / 46,0 |
| Mapa 2018 %RMSE / mediana | 40,1 / 0,81 | 39,3 / 0,85 |
| Mapa 2018, suma tertiary / secondary / primary | 0,71 / 0,88 / 0,97 | 0,74 / 0,92 / 1,01 |

Rosną głównie punkty już za wysokie (PD4 1,85 → 1,92, PD8 1,88 → 2,04, PD24 4,93 → 5,17). Za niskie punkty Retkinii zostają bez zmian (PD18 0,26, PD26 0,35 → 0,36, PD27 0,33 → 0,37).

**Wniosek:** ruch wewnątrz miasta spoza ankiety GUS istnieje (źródła niżej), ale grawitacyjna macierz między heksami 3 km rozkłada go źle. Ładuje centrum, a omija osiedla. Błąd na ulicach jest przestrzenny: arterie w centrum za wysokie, ulice zbiorcze osiedli (Retkinia, Teofilów, Widzew) za niskie. Kolejny krok to sprawdzić, którędy ruch z osiedla wyjeżdża w modelu, zaczynając od Retkinii.

## Źródła: dostawy i jazdy zawodowe

| Źródło | Co mówi |
|---|---|
| GUS Mobilność 2024, uwagi metodologiczne | „Podróż” **nie obejmuje** przejazdów służbowych osób zawodowo przewożących osoby lub rzeczy: kierowcy ciężarówek, autobusów i taksówek, kurierzy, listonosze. Sprawy służbowe innych osób są wliczone. Popyt mieszkańców w modelu z definicji nie ma tego ruchu. |
| GPR 2025 (nasze liczniki) | Dostawcze w lekkich: Łódź 9,1% (4 punkty), poza Łodzią 9,7% (90 punktów, mediana 8,6%, zakres 4,5–16,2%) |
| Kraków, wloty 2024 ([kk24.info](https://kk24.info/19719-2a/)) | dostawcze 6,3%, osobowe 87,7% ruchu |
| Kraków, raport BIP ([bip.krakow.pl](https://www.bip.krakow.pl/plik.php?zid=202228&wer=0&new=t&mode=shw)) | lekkie dostawcze 6,7–12,7% w punktach (rok nieustalony) |
| Vademecum CUPT 2017 ([pdf](https://www.cupt.gov.pl/wp-content/uploads/2024/06/vademecum_do_modelowania_ruchu_552.pdf)) | Warszawa (Transprojekt 1994): ok. 122,5 tys. przejazdów dostawczych na dobę wewnątrz aglomeracji; dane stare |
| Ewert, Nagel 2026; MATSim `small-scale-traffic-generation` ([README](https://github.com/matsim-org/matsim-libs/blob/master/contribs/small-scale-traffic-generation/README.md)) | Berlin: ruch komercyjny małej skali 11,6 mln pojazdokm/dzień roboczy. Gotowy generator w MATSim (cele wg zatrudnienia w branżach, nie heksy) |

Rząd wielkości: dostawcze ok. 6–10% ruchu lekkiego, a do tego taksówki i przewóz osób. Liczby z Krakowa i CUPT pochodzą z wyszukiwarki (treść nie czytana w całości), oznaczone w `docs/ZRODLA.md`.

## Retkinia (D38d, run d37c)

Skrypt `output/d33/retkinia.py` (poza repo): nazwy ulic z OSM, trasy przy pustej sieci podróży autem z i do osiedla (koszt jak berlin7), Mapa 2018 wg ulic.

- **Generowanie ruchu w normie:** 54,7 tys. podróży autem na dobę do i z osiedla (mieszkańcy Łodzi 42 tys.), ok. 0,82 podróży kierowcy na mieszkańca. Średnia miasta to 0,85.
- **Kierunki:** 66% wyjazdów mieszkańców jedzie na wschód (do centrum), na południe i południowy zachód 13%, na zachód prawie 0 (cele tylko w Łodzi, D38 off).
- **Model kieruje ruch na arterię o 4 pasach:**

| Ulica (Mapa 2018, mediana odcinków) | Pomiar | Model | Model / pomiar | Pasy na kierunek w sieci |
|---|---|---|---|---|
| al. Bandurskiego | 21 000 | 29 000 | **1,38** | 3–4 |
| Konstantynowska | 18 600 | 17 600 | 0,95 | 1–2 |
| Maratońska | 14 300 | 15 400 | 1,08 | 1–2 |
| al. Wyszyńskiego (SMH PD26: 0,35) | 13 000 | 8 500 | **0,66** | 2–3 |
| al. Waltera-Janke | 22 200 | 11 200 | **0,51** | 1–3 |
| Krakowska | 22 000 | 13 800 | 0,63 | 1–2 |
| Popiełuszki | 8 500 | 3 800 | **0,45** | 1 |
| Kusocińskiego (SMH PD27: 0,33) | 7 300 | 3 600 | **0,49** | 1 |
| Retkińska (SMH PD18: 0,26) | 7 600 | 6 200 | 0,81 | 2 |

Dalej ten sam ruch wjeżdża na al. Włókniarzy: PD4 ma 1,85 pomiaru. Pasy w sieci zgadzają się z tagami OSM (`lanes` na drogach dwukierunkowych to suma obu kierunków).

**Wniosek:** wszystkie ulice miejskie mają tę samą prędkość swobodną (42,5 km/h). Szeroka arteria nie korkuje się w modelu (3420 poj./h na kierunek), więc najkrótsza trasa zbiera ruch z całego osiedla. W rzeczywistości sygnalizacja i korki na Bandurskiego/Włókniarzy rozkładają go na równoległe ulice zbiorcze (Wyszyńskiego, Waltera-Janke, Krakowska, Popiełuszki). Ten sam wzorzec pasuje do miasta: arterie w centrum za wysokie (PD4, PD8, PD17), ulice zbiorcze za niskie. Dochodzi brak celów poza miastem na zachodzie (Konstantynów, Pabianice). Kandydat do testu: opóźnienie na skrzyżowaniach z sygnalizacją (węzły OSM `highway=traffic_signals`), zamiast jednej prędkości dla wszystkich klas ulic.

### Retkinia, część 2: korki i kierunki

**Korki w modelu** (run a1d, jedyny z zapisanymi czasami godzinowymi linków, `output/tomtom/a1d.npz`; czas przejazdu / czas swobodny):

| Ulica | 7–9 | 11–13 | 15–18 |
|---|---|---|---|
| Retkińska | 3,14 | 1,29 | 1,35 |
| Konstantynowska | 3,12 | 1,37 | 3,01 |
| Maratońska | 3,07 | 1,10 | 1,97 |
| al. Bandurskiego | 2,66 | 1,04 | 1,36 |
| al. Wyszyńskiego | 1,42 | 1,03 | 1,32 |
| Krakowska | 1,14 | 1,06 | 1,21 |
| al. Waltera-Janke | 1,14 | 1,03 | 1,06 |

Bandurskiego korkuje się rano, a Waltera-Janke i Krakowska są prawie wolne, a mimo to puste. **Hipoteza „arterie bez korków” z części 1 nie trzyma się.** Ruch nie wybiera tych ulic, bo prowadzą w kierunkach, do których model prawie nie wysyła aut: na południe i południowy wschód jedzie 7% wyjazdów z osiedla.

**Kierunki wynikają z rozkładu miejsc pracy.** Patrząc z Retkinii: wschód (E-SE + E-NE) to 67% miejsc pracy mieszkańców Łodzi w modelu, południe (S-SW + S-SE) 6,6%. Waga budynku pracy w `plans.py` to sam obrys OSM (`area_m2 = geometry.area`), bez kondygnacji. Domy mają już obrys × kondygnacje z BDOT (D28). Budynki niemieszkalne w Łodzi wg BDOT:

| Funkcja BDOT | Obrys, ha | Mediana kondygnacji | Powierzchnia × kondygnacje, ha |
|---|---|---|---|
| magazyn | 281 | 1 | 353 |
| produkcyjny | 235 | 1 | 348 |
| siedziba firmy lub firm | 91 | 2 | 280 |
| obiekt handlowo-usługowy | 84 | 1 | 119 |

| Obszar | Udział obrysu | Udział obrysu × kondygnacje |
|---|---|---|
| centrum (6 × 5 km) | 21,4% | 32,0% |
| wschodni Widzew | 28,4% | 23,4% |
| pas południowy | 11,9% | 9,3% |

Magazyn ma na pracownika kilka razy więcej powierzchni niż biuro. Do tego żadna waga nie uwzględnia gęstości zatrudnienia w danym typie budynku. Kandydat: waga pracy = obrys × kondygnacje × gęstość zatrudnienia wg funkcji BDOT (ZAŁOŻENIE, potrzebne źródło gęstości). Zmiana przesunie cele z hal na wschodzie do centrum. Czy zwiększy ruch na południowych ulicach Retkinii, nie wiadomo. Pas południowy przy kondygnacjach traci, więc tamtejszy niedobór może wynikać z ruchu przez osiedle (Pabianice, Konstantynów; cele mieszkańców Łodzi tylko w mieście), czego bez danych O-D nie rozstrzygnę.

## Test: waga miejsc pracy z BDOT (D38e, 2026-12-21)

`plans.py work_weight=bdot_jobs` (domyślnie `osm_area`; „off” daje plany d37c bajt w bajt, sha256 sprawdzony): waga budynku pracy = obrys BDOT × kondygnacje / m² na etat wg funkcji BDOT. Gęstości z HCA Employment Density Guide 2015, s. 29: biura 15 (12–13 NIA), handel 20 (15–20), przemysł 36, magazyny 80 (70–95). Galerie i hipermarkety 60 i reszta 40 to ZAŁOŻENIA bez źródła. Lokal w budynku mieszkalnym liczy tylko parter. W budynku BDOT leży 18 791 z 24 524 miejsc pracy, reszta ma obrys OSM / 40.

Udział miejsc pracy mieszkańców Łodzi: centrum 21 → 41%, wschodni Widzew 30 → 19%, pas południowy 12 → 6%. Pierwsza wersja z galeriami jako handlem (20 m²) dawała Galerii Łódzkiej ok. 6,7 tys. etatów, stąd osobna grupa 60 m².

**Ciepły start:** `pipeline/swap_destinations.py` zostawia mieszkańcom plan ze stanu kalibracji (typy, godziny, tryby), podmienia tylko miejsca (x, y, link), usuwa trasy i alternatywne plany. W objeździe dom–dom z autem albo rowerem wszystkie nogi dostają ten tryb (ERRORS 44; 221 nóg). Test tożsamości: z planami d37c wszystkie 58 706 osób bez zmiany miejsca. **Kontrola d38v** to ta sama podmiana ze starymi miejscami.

| Lekkie | d37c | d38v (kontrola) | d38w (waga BDOT) |
|---|---|---|---|
| GPR dopasowanie %RMSE / GEH<5 | 24,3 / 33 | 24,2 / 30 | 25,7 / 31 |
| GPR walidacja %RMSE / GEH<5 | 26,5 / 19 | 26,1 / 18 | 27,5 / 18 |
| SMH dopasowanie / walidacja %RMSE | 39,1 / 42,7 | 38,4 / 39,2 | 41,2 / 40,5 |
| Mapa 2018 %RMSE / mediana | 40,1 / 0,81 | 40,3 / 0,79 | 40,7 / 0,78 |
| Mapa 2018 tertiary / secondary / primary | 0,71 / 0,88 / 0,97 | 0,69 / 0,86 / 0,94 | 0,69 / 0,84 / 0,90 |
| Retkinia, Mapa 2018 (suma) | 0,89 | 0,87 | 0,84 |
| PD18 / PD26 / PD27 (Retkinia) | 0,26 / 0,35 / 0,33 | 0,26 / 0,33 / 0,33 | 0,24 / 0,32 / 0,33 |

Runy GHA: d38v 50785041557, d38w 50785041327. **Wynik negatywny:** d38w jest gorszy od kontroli na licznikach dopasowania (GPR 24,2 → 25,7, SMH 38,4 → 41,2). Tracą punkty na południu i wschodzie (PD11 0,77 → 0,49, PD22 0,68 → 0,39, PD10 0,73 → 0,64), a za wysokie w centrum spadają tylko trochę (PD8 1,83 → 1,63, PD17 1,36 → 1,28). Retkinia bez zmian. `work_weight` zostaje `osm_area`. Gęstości HCA dotyczą powierzchni netto biur w Wielkiej Brytanii i pewnie zawyżają centrum. Bez danych o zatrudnieniu w dzielnicach nie da się ich skalibrować.

## Trasy TomTom z Retkinii (D38f, 2026-12-21)

`pipeline/tomtom_retkinia.py`, wariant A (odpowiedzi tylko w pamięci, w repo agregaty `reports/tomtom_lodz/retkinia.json`). 3 punkty startu na osiedlu × 6 celów (centrum, Manufaktura, Rzgowska, Widzew, Teofilów, Pabianice) × 07:30 i 12:30 typowego wtorku = 36 zapytań (+1 testowe), wszystkie HTTP 200; budżet 447 / 800. Model: najkrótsze trasy po czasach linków a1d z tej samej godziny + koszt odległości berlin7. Ulica jest „użyta”, gdy trasa jedzie nią ≥ 300 m. Test metody na trasach samego modelu: zgodność zbiorów ulic (Jaccard) 0,94.

| Ulica | trasy TomTom | trasy modelu | wspólne |
|---|---|---|---|
| al. Bandurskiego | 7 | 0 | 0 |
| al. Mickiewicza | 6 | 0 | 0 |
| al. Włókniarzy | 0 | 3 | 0 |
| al. Wyszyńskiego | 2 | 9 | 1 |
| al. Waltera-Janke | 3 | 6 | 1 |
| Krakowska | 12 | 6 | 6 |
| Popiełuszki | 8 | 7 | 6 |
| Kusocińskiego | 18 | 21 | 14 |
| Retkińska | 6 | 2 | 0 |
| Konstantynowska | 14 | 18 | 14 |

Zgodność zbiorów ulic średnio 0,54. Czas modelu / TomTom: rano 1,14, w południe 0,81.

**Wnioski:**
- Do centrum TomTom jedzie al. Bandurskiego i Mickiewicza, a model a1d w szczycie ich unika, bo ma tam za duży korek (2,66 czasu swobodnego). Dlatego w modelu jedzie Wyszyńskiego i Włókniarzy.
- Ulice zbiorcze Retkinii (Wyszyńskiego, Kusocińskiego, Waltera-Janke, Popiełuszki) model wybiera w trasach tak często jak TomTom albo częściej. **Ich niedobór nie wynika z wyboru trasy, tylko z tego, że w tych kierunkach jedzie za mało podróży** (ruch na przelot z Konstantynowa, Pabianic i Lutomierska oraz cele, których model nie ma).
- Wyjątek: Retkińska (TomTom 6, model 2) i Krakowska (12 / 6) model omija.

Ograniczenia: a1d to starszy model niż d37c (czasy godzinowe są tylko dla a1d). Trasa TomTom to trasa najszybsza dla jednego kierowcy, a nie rozkład kierowców. 36 tras z 3 punktów to mała próba.
