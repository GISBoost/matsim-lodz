# Przegląd literatury: estymacja macierzy O-D ruchu tła z natężeń (ODME)

Data: 2026-12-10. Cel: tło metodyczne dla estymacji tła Łodzi (L6, D9). Tylko liczby z otwartych źródeł; wnioski własne są oznaczone **[wniosek własny]**.

## Kontekst (stan repo, `reports/L6_tlo/l6.md`, `k2_od_l6f_lcv.json`, `pipeline/background_od.py`)

| Element | Stan L6 (baza f, 50 it.) |
|---|---|
| A priori | grawitacja `w_o · w_d · exp(−t/τ)`, τ = 30 min, trasy swobodne |
| Korekta | mnożnikowa, w przestrzeni log: `T_ij *= exp(Σ f·log(cel/przypisane) / max(1, Σ f))`, mnożnik licznika obcięty do [0,05; 20], bez członu kary za odejście od a priori |
| Strefy | 26 wjazdów + 26 wyjazdów, 78 stref „gmina” (31 jednostek gmin ŁOM + 47 heksów 3 km); końce: 20 budynków na strefę (waga powierzchni), jak agenci |
| Niewiadome / równania | **10 316 par O-D z licznikiem na trasie** / **83 liczniki dopasowania** (63 GPR + 20 SMH); walidacja 41 punktów |
| Wynik | 300 it.: para H21 → H14 = 71 429/dobę, walidacja %RMSE 106%; 50 it.: 47%. Liczba iteracji wybrana na punktach walidacji |

Uwaga do pytań: tytuł podręcznika FHWA to *Travel Model Validation and **Reasonableness** Checking Manual*. FHWA (2010) nie podaje własnej tabeli %RMSE wg klas, tylko wykres przykładowych wytycznych stanów (Ohio, Floryda, Oregon), patrz pyt. 5.

Status weryfikacji:
- **PT**: otwarty pełny tekst.
- **RA**: otwarty rekord bibliograficzny (RePEc/IDEAS lub repozytorium) z abstraktem; DOI sprawdzony przekierowaniem doi.org, jeśli zaznaczono „DOI ✓”.
- **W**: treść znana tylko ze źródła wtórnego (wskazanego).
- **N**: niezweryfikowane.

---

## 1. Niedookreślenie i przeuczenie ODME

| Teza | Liczby / warunki | Źródło | Status |
|---|---|---|---|
| Same liczniki rzadko wyznaczają jedną macierz, więc dokładność trzeba szacować. Proponują miarę MPRE (maksymalny możliwy błąd względny) jako górne ograniczenie błędu dopasowanej macierzy, liczone jako zadanie kwadratowe. | W abstrakcie brak liczb. | Yang, Iida, Sasaki (1991) | RA, DOI ✓ |
| Cztery reguły lokalizacji liczników wyprowadzone z MPRE: (1) pokrycie O-D (każda para ma część ruchu na ≥ 1 liczniku), (2) maksymalny udział pary w natężeniu linku, (3) maksymalne przechwycenie ruchu, (4) niezależność liniowa liczników. | Rozwiązanie: ILP i heurystyki. | Yang, Zhou (1998); treść reguł wg Koch i in. (2018) | RA (Yang, Zhou), PT (Koch) |
| Korekta macierzy (GLS) w eksperymentach laboratoryjnych jest słaba, gdy liczba niewiadomych (par O-D) przewyższa liczbę niezależnych równań (liczników); r = niewiadome / niezależne równania. | **r = 4,94** (870 par, 208 linków, 32 zależne, liczone **wszystkie** linki, liczniki bez błędu): rozproszenie wierszy MAPD 86,8% → 72,0%; zawyżenie o 30% MAPD 30,0% → 19,9%. **r = 1,08** (208 par, 208 linków): zawyżenie o 30% 30,0% → 1,6%; rozproszenie 30,2% → 5,2%. Podpis tab. 2 zamienia pary i linki; tekst i r = 870/176 są spójne. | Marzano, Papola, Simonelli (2007, TRISTAN VI, tab. 2–3); wersja czasopismowa (2009) | PT (2007), RA (2009), DOI ✓ |
| W statyce r ≫ 1 jest normą, więc korekta może wnosić duże obciążenie. Wyjście: kontekst dynamiczny z regułą zmienności (np. stałe udziały rozkładu), który obniża r do ≤ 1. | Abstrakt 2009: zadowalająca korekta przy kilku przedziałach czasu do 3 min. | Marzano i in. (2009) | RA |
| Kontrolowane porównanie: korekta komórkowa vs czynniki O/D vs 5 współczynników grawitacji, ta sama a priori, liczniki i równowaga. Korekta komórkowa najlepiej dopasowuje liczniki kalibracji (65 z 66 warunków), ale najgorzej odtwarza macierz (45 z 66). | EMA: 74 strefy, 5 402 pary, 13–104 liczniki kalibracji (5–40%), 52 odłożone; Chicago: 387 stref, 149 382 pary, 109–436 liczników. Przy 10% pokrycia i poprawnej strukturze OD CPC 0,963 / 0,981 (grawitacja) vs 0,837 / 0,831 (komórkowa); NRMSE kalibracji EMA 0,010 (komórkowa) vs 0,057 (grawitacja). Przewaga na licznikach odłożonych maleje z pokryciem: EMA 0,217 (10%) → 0,142 (40%). Przy złej strukturze grawitacji przewaga znika lub się odwraca. | Li, Chen, Jin (2026), arXiv, **preprint bez recenzji** | PT |
| **Łódź [wniosek własny]:** r ≈ 10 316 / 83 ≈ **124** (więcej, jeśli część liczników jest zależna). To dwa rzędy wielkości ponad próg r ≈ 1 z Marzano; fantomowa para przy 300 it. jest spodziewanym objawem, nie błędem kodu. | Model czynnikowy O/D: 104 + 104 ≈ 208 parametrów (r ≈ 2,5); τ + wagi typów stref: r < 1. | obliczenie z `k2_od_l6f_lcv.json` | — |

## 2. Regularyzacja: GLS z a priori, gradient Spiessa, wczesne zatrzymanie

| Teza | Liczby / warunki | Źródło | Status |
|---|---|---|---|
| Estymator GLS łączy macierz z próby lub z modelu (a priori) z licznikami przez macierz przypisania: min ½(x − d̂)ᵀZ⁻¹(x − d̂) + ½(f̂ − Mx)ᵀW⁻¹(f̂ − Mx). Z i W to kowariancje błędu a priori i błędu licznika/przypisania. Wariancja GLS jest niższa niż samego a priori; przy obciążeniu a priori lub błędnej specyfikacji przypisania porównanie powinno iść po MSE (ryzyku). | Wzór wg Marzano i in. (2007), r. (2). | Cascetta (1984) | RA, DOI ✓; wzór PT (Marzano 2007) |
| Przy Z = I i dokładnych licznikach rozwiązanie GLS jest rzutem a priori na zbiór macierzy zgodnych z licznikami, więc nie jest dalej od prawdy niż a priori (w normie euklidesowej). Nie gwarantuje poprawy każdego wskaźnika (MAPD, RMSPE). | Przypis 1. | Marzano i in. (2007) | PT |
| Metoda Spiessa: problem dwupoziomowy, min ½Σ(v − v̂)² przy równowadze; gradient liczony przy stałych udziałach ścieżek; kierunek mnożony przez g, więc zera zostają zerami; optymalny krok liczony analitycznie. **Oryginał nie ma członu odchylenia od a priori**; strukturę chroni tylko kierunek ∝ g i mała liczba iteracji. | Noriega i Florian dodają człon (1 − γ)/2 · Σ(g − ĝ)². | Spiess (1990), opis wg Noriega, Florian (2009) | **N** (oryginał), PT (opis) |
| Człon a priori zmienia wynik nawet przy 5 iteracjach. Bez członu (γ = 1) dopasowanie natężeń R² 0,82 → 0,96, ale R² macierzy względem pierwotnej tylko 0,81, popyt +2,5% (56 219 → 57 611). Przy γ = 0,8: R² natężeń 0,88, R² macierzy 0,99. Wniosek autorów: człon popytu jest pożądany dla zachowania struktury. | Winnipeg: 154 strefy, 2 975 linków, 70 liczników, 5 it.; Montreal: 1 425 stref, 536 liczników, 3 klasy, γ 0,9997–1. | Noriega, Florian (2009) | PT |
| Praktyka komercyjna (Aimsun, metoda gradientowa): więcej iteracji = większa deformacja macierzy. R² popytu skorygowanego względem pierwotnego: 0,88 po 1 it., 0,77 po 7 it.; rośnie udział krótkich podróży. Waga licznika (weight 3) daje 76% GEH < 5, ale R² macierzy spada z 0,8143 do 0,7138; autor ostrzega przed przeuczeniem. | 1 236 stacji detektorów, model z Emme; nota firmowa. | Saifuzzaman (2019) | PT, **źródło przemysłowe bez recenzji** |
| Wczesne zatrzymanie gradientu dla najmniejszych kwadratów jest regularyzacją: kompromis obciążenie–wariancja, za późno = przeuczenie. Dla operatora skończonego rzędu (macierz) jest odpowiedniość jeden do jednego z regularyzacją Tikhonova (ridge); związek z iteracjami Landwebera. | Liczba iteracji pełni rolę parametru regularyzacji. | Yao, Rosasco, Caponnetto (2007), §1 i §3.1 | PT |
| Model ME2: najbardziej prawdopodobna macierz zgodna z licznikami przy znanych trasach (minimum informacji / maksimum entropii względem a priori). | — | Van Zuylen, Willumsen (1980) | RA (DOI z PII nie sprawdzony) |
| **[wniosek własny]** Korekta L6 to wariant mnożnikowy z rodziny ME2/MART bez kary za odejście od a priori. Przy zgodnych celach zbiega do dokładnego dopasowania; przy szumie i r ≫ 1 przerzuca różnicę na pary będące jedynym nośnikiem licznika (H21 → H14). Wczesne zatrzymanie działa jak ridge o nieznanej wadze, a obcięcie mnożnika [0,05; 20] na iterację nie ogranicza skumulowanego wzrostu. | Wariant `bound0` (para ≤ 10× wzorca) ograniczał i psuł dopasowanie, bo skala wspólna ucina główne pary (l6.md). | — | — |

## 3. Natężenia modelowe i wtórne jako pseudo-pomiary

| Teza | Liczby / warunki | Źródło | Status |
|---|---|---|---|
| Rama GLS przyjmuje każdą informację z jej kowariancją: a priori może pochodzić z „modelu”, a wiarygodność wchodzi przez Z i W. Pseudo-pomiar = dodatkowy wiersz f̂ z dużą wariancją w W. | W abstrakcie brak wartości wag. | Cascetta (1984); Cascetta, Nguyen (1988) | RA (1984); Cascetta, Nguyen: tylko rekord bibliograficzny |
| Do danych wejściowych (komórki a priori, końce podróży, liczniki) należy przypisać wagi wg względnej dokładności i raportować założenia wag. | TAG M3.1 §8.3.12. | DfT (2026) | PT |
| Liczniki jako ograniczenia ME: min. 2 tygodnie ATC, struktura pojazdów z MCC; grupować w krótkie screenline'y, unikać pojedynczych punktów, bo ME kompensuje błędy stref, konektorów, sieci i wyboru trasy. | TAG M3.1 §8.3.7–8.3.8. | DfT (2026) | PT |
| Liczniki odłożone sprawdzają prognozę natężeń, ale same nie dowodzą poprawności macierzy; potrzebne niezależne dane o generacji i rozkładzie podróży. | Patrz pyt. 1. | Li i in. (2026) | PT, preprint |
| Szum w licznikach (błąd pomiaru lub przypisania) pogarsza korektę względem wariantu z licznikami dokładnymi. | Eksperyment (b), szczegóły w Papola, Marzano (2006). | Marzano i in. (2007) | PT (opis), 2006: N |
| **Nie znalazłem** źródła, które bada wprost natężenia z innego modelu lub z map hałasu jako pseudo-pomiary ODME i podaje dla nich wagę. | — | — | **N** (luka) |
| **[wniosek własny]** Warstwa 2018: wartości przypisane do ciągów ulic z ok. 155 miejsc pomiaru i interpolacji (`mapa_akustyczna_2018.md`). Błędy w ciągu są skorelowane, więc ~3 000 odcinków to dużo mniej niezależnych obserwacji. Mediana 1,09 względem pomiarów mówi o obciążeniu; do W potrzebny jest rozrzut (np. IQR ilorazu), którego jeszcze nie policzono. Nie spełnia kryterium TAG dla ograniczeń (nie jest ATC). | — | — | — |

## 4. Wielkość stref i przypięcie końców podróży

| Teza | Liczby / warunki | Źródło | Status |
|---|---|---|---|
| Mniejsze strefy: krótsze podróże, więcej podróży międzystrefowych, lepszy iloraz model/pomiar i niższy %RMSE względem pomiarów. Wpływ położenia centroidu przy małych strefach jest mieszany i słaby. Szczegółowa sieć jest lepsza niezależnie od stref, a na zgrubnej sieci większe strefy dają mniejszy błąd. | 11 układów stref, 2 poziomy sieci, model stanowy Idaho. Liczb %RMSE w abstrakcie brak. | Chang, Khatib, Ou (2002) | RA (DOI z IDEAS) |
| Losowy wybór konektorów daje duże wahania natężeń na linkach, V/C i łącznego czasu. Zmiana liczby konektorów tego nie naprawia, a więcej konektorów często zaniża czas podróży i średnie obciążenie linku. Proponują optymalizację konektorów. | Siatka syntetyczna, SR-41 (Kalifornia), Sacramento. Liczb w abstrakcie brak. | Qian, Zhang (2012) | RA (DOI z IDEAS) |
| Pominięcie podróży wewnątrzstrefowych istotnie zmienia prędkości, natężenia i kongestię; **ulice lokalne są wrażliwsze niż sieć główna**. | Podejście stochastyczne; liczb w abstrakcie brak. | Manout, Bonnel (2019) | RA (DOI z IDEAS) |
| Strategie po stronie popytu (rozproszenie końców) radzą sobie z agregacją przestrzenną lepiej niż strategie po stronie podaży (konektory). Dodanie popytu wewnątrzstrefowego nie wystarcza; definicja konektorów nadal ma znaczenie. | Kilka studiów przypadku. | Manout, Bonnel, Pacull (2021) | RA (DOI z IDEAS) |
| Rozdzielczość sieci i stref musi być spójna: zgrubne strefy przy szczegółowej sieci zaniżają kongestię, zbyt zgrubna sieć ją zawyża. | Baltimore. | Cui, Moeckel (2020) | RA (DOI z IDEAS) |
| Strefy większe niż wynika ze szczegółowości sieci uniemożliwiają realistyczne konektory i zniekształcają natężenia w sąsiedztwie. Wiele konektorów ładuje ruch na obrzeżach strefy i zaniża ruch w jej wnętrzu. W obszarze szczegółowym strefy powinny generować podobny, niewielki ruch (rzędu 200–300 podróży/h na strefę). Konektory nie powinny okrążać punktów pomiaru. Oprogramowanie rozkładające końce w strefie pozwala na większe strefy. | TAG M3.1 §2.3.9–2.3.11, §2.4.15, przypis 2. | DfT (2026) | PT |
| **[wniosek własny]** L6 już rozprasza końce po 20 budynkach na strefę, zgodnie z kierunkiem Manout i in. (2021). Problemem są heksy brzegowe z małą powierzchnią budynków (H20: 1,2 km² w mieście; H21 przy lotnisku): niska waga a priori i jedyny nośnik liczników na zachodzie. Incydencja z 20 par punktów ma krok 0,05, więc rzadkie przejazdy przez licznik są słabo rozdzielone. | `l6.md`, S1 `od_warnings` 25,9× i 16,2× mediany. | — | — |

## 5. Kryteria walidacji i niezależny zbiór walidacyjny

| Teza | Liczby / warunki | Źródło | Status |
|---|---|---|---|
| %RMSE = RMSE / średnia pomiarów × 100. Podawać wg klasy drogi lub klasy natężeń; jedna liczba regionalna jako test zdał/nie zdał ma małą wartość, podobnie „standard” R² 0,88. Wytyczne to nie normy; metoda dojścia do dopasowania jest równie ważna jak samo dopasowanie (ryzyko nadmiernej manipulacji modelem). | §9.1, s. 9-8–9-18. | FHWA (2010) | PT |
| Przykładowe cele %RMSE (natężenia dobowe; **odczyt z wykresu, ±2 pp**). Floryda dopuszczalne: ~100% (środek klasy 2,5 tys.), 45% (7,5 tys.), 35% (12,5 tys.), 30% (17,5 tys.), 27% (25 tys.), 25% (40 tys.), 20% (55 tys.). Floryda pożądane: 45, 35, 27, 25, 15, 15, 10, 10% (do 75 tys.). Ohio: krzywa od ~100% przy najmniejszych natężeniach do ~12% przy ~100 tys. Oregon: ~43% (7,5 tys.), 28% (15 tys.), 25% (30 tys.), 30% (50 tys.), 19% (75 tys.). Michigan DOT: screenline'y 5%, cutline'y 10%. | Rys. 9.8, s. 9-20; s. 9-18. | FHWA (2010) | PT |
| Porównanie z danymi użytymi do estymacji lub kalibracji jest słabszą walidacją niż porównanie z danymi niezależnymi; walidacja czasowa (backcast, forecast) z definicji używa danych spoza estymacji. | §1.4 (typy kontroli walidacyjnych). | FHWA (2010) | PT |
| Każda zmiana modelu, która zmniejsza różnicę model–pomiar, jest kalibracją; walidacja to porównanie z danymi niezależnymi od kalibracji. Spełnienie kryteriów nie dowodzi przydatności modelu. | §3.2.2, §3.3.1. | DfT (2026) | PT |
| Screenline'y: różnica < 5% pomiaru w prawie wszystkich (~95%); co najmniej 5 linków; wyniki raportować osobno dla: (a) danych użytych do budowy macierzy, (b) ograniczeń ME, (c) niezależnej walidacji. | Tab. 1, §3.3.7–3.3.8. | DfT (2026) | PT |
| Linki i relacje skrętne, natężenia **godzinowe**, > 85% przypadków: < 700 poj./h w granicy 100 poj./h; 700–2 700 poj./h w granicy 15%; > 2 700 poj./h w granicy 400 poj./h; albo GEH < 5, GEH = √(2(M − C)² / (M + C)). Spełnienie jednego z kryteriów wystarcza. | Tab. 2, §3.3.10–3.3.11. | DfT (2026) | PT |
| Zmiany wnoszone przez ME mają być nieistotne: komórki macierzy nachylenie 0,98–1,02, wyraz wolny ≈ 0, R² > 0,95; końce stref nachylenie 0,99–1,01, R² > 0,98; rozkład długości podróży: średnia i odchylenie w granicy 5%; macierz sektorowa w granicy 5%. Gdy walidacji nie da się osiągnąć bez przekroczeń, ograniczyć ME i raportować niższą jakość walidacji: „matrix estimation should not be allowed to make significant changes to the prior matrices”. | Tab. 5, §3.3.3, §8.3.14–8.3.17. ME zmienia tylko niezerowe komórki a priori (§8.3.2). | DfT (2026) | PT |
| Hierarchia danych: screenline'y do rozszerzania danych źródłowych, do kalibracji (ME) i do walidacji; walidacyjne powinny przecinać ruch wewnątrz sektorów wyznaczonych przez kalibracyjne. Gdy danych brakuje, dopuszczalne jest użycie etapowe z raportem zmiany. | §4.2. | DfT (2026) | PT |
| Po korekcie model potrzebuje nowych danych do walidacji (próba odłożona lub przed/po), co w praktyce rzadko się robi. | §1. | Marzano i in. (2007) | PT |
| Praktyka badawcza: 20% linków odłożonych na stałe, rozłącznych z kalibracją; waga regularyzacji wybierana walidacją krzyżową **wyłącznie na licznikach kalibracji**. | §2.5, §3.1. | Li i in. (2026) | PT, preprint |
| **[wniosek własny]** GEH < 5 jest zdefiniowane dla natężeń godzinowych. GEH rośnie z √(skali natężenia), więc dla natężeń dobowych (×10–12) ten sam błąd względny daje GEH ok. 3–3,5× wyższy; progu 5 nie stosować do dobowych SDR. Wybór 50 iteracji na 41 punktach walidacji to wg definicji TAG kalibracja, więc %RMSE 47% nie jest walidacją niezależną. | — | — | — |

---

## Zalecenia dla estymacji tła Łodzi

1. **Rozdzielić wybór iteracji od walidacji.** Liczbę iteracji (lub wagę członu a priori) dobierać walidacją krzyżową na 83 licznikach dopasowania, np. 5 foldów z blokami przestrzennymi. 41 punktów walidacji zostawić nietkniętych do jednego raportu końcowego (TAG §3.3.1, Li i in. 2026). Obecne 47% opisać jako błąd na zbiorze strojenia.
2. **Zmniejszyć liczbę stopni swobody przed korektą komórek.** Etap 1: kalibrować τ i czynniki typów stref lub czynniki O/D (r ≈ 2,5 zamiast ≈ 124). Etap 2: ewentualna korekta komórek z jawnym członem a priori (GLS lub Spiess z członem popytu, Noriega i Florian 2009), zamiast samego wczesnego zatrzymania. Uzasadnienie: Marzano (korekta działa przy r ≈ 1), Li i in. (komórkowa korekta = najlepsze dopasowanie, najgorsza macierz).
3. **Raportować zmiany macierzy wg TAG tab. 5 jako diagnostykę.** Liczyć R² i nachylenie komórek oraz końców stref, średnią podróży i macierz sektorów względem wzorca grawitacyjnego dla każdego wariantu (i10…i300). To da mierzalny próg zamiast samego `od_warnings` S1. Wzorzec grawitacyjny sam jest ZAŁOŻENIEM, więc progi TAG traktować jako sygnał, nie jako kryterium zaliczenia.
4. **Dane 2018 i SMH tab. 3 zostawić do walidacji rzędu wielkości (zgodnie z D5).** Jeśli kiedyś jako pseudo-pomiary: tylko zagregowane w screenline'y, z wariancją policzoną z rozrzutu ilorazu 2018/pomiar i ciągiem ulic liczonym jako jedna obserwacja, z wagą wyraźnie niższą niż GPR. Literatury z gotową wagą dla takich danych nie znalazłem.
5. **Zachodnia Łódź: problem stref i pokrycia, nie iteracji.** Do decyzji: scalić H20/H21 z sąsiednimi heksami lub gminami albo dać im minimalną wagę a priori. Liczniki na zachodzie grupować w krótki screenline jako ograniczenie, zamiast pojedynczych punktów (TAG §8.3.7). W raporcie walidacji podawać %RMSE wg klas natężeń dobowych (FHWA rys. 9.8), a GEH tylko dla natężeń godzinowych.

---

## Bibliografia

| Pozycja | DOI / URL | Status |
|---|---|---|
| Cascetta E. (1984). Estimation of trip matrices from traffic counts and survey data: a generalized least squares estimator. *Transportation Research Part B* 18(4–5), 289–299. | https://doi.org/10.1016/0191-2615(84)90012-2 ; https://ideas.repec.org/a/eee/transb/v18y1984i4-5p289-299.html | RA, DOI ✓ |
| Cascetta E., Nguyen S. (1988). A unified framework for estimating or updating origin/destination matrices from traffic counts. *Transportation Research Part B* 22(6), 437–455. | https://ideas.repec.org/a/eee/transb/v22y1988i6p437-455.html | tylko rekord bibliograficzny (wyszukiwarka) |
| Chang K.-T., Khatib Z., Ou Y. (2002). Effects of zoning structure and network detail on traffic demand modeling. *Environment and Planning B* 29(1), 37–52. | https://doi.org/10.1068/b2742 ; https://ideas.repec.org/a/sae/envirb/v29y2002i1p37-52.html | RA |
| Cui Y., Moeckel R. (2020). Defining the resolution of a network for transportation analyses: a new methodology and algorithm. *Environment and Planning B* 47(9), 1639–1654. | https://doi.org/10.1177/2399808319834309 ; https://ideas.repec.org/a/sae/envirb/v47y2020i9p1639-1654.html | RA |
| DfT (2026). TAG Unit M3.1 Highway Assignment Modelling, May 2026. Department for Transport. | https://assets.publishing.service.gov.uk/media/6a033d074fb0713aa63ea802/tag-m3-1-highway-assignment-modelling.pdf | PT |
| FHWA / Cambridge Systematics (2010). Travel Model Validation and Reasonableness Checking Manual, Second Edition (final 24.09.2010). | https://rosap.ntl.bts.gov/view/dot/55924/dot_55924_DS1.pdf | PT |
| Koch T., van der Mei R., Dugundji E. (2018). The optimization of traffic count locations in multi-modal networks. *Procedia Computer Science* 130, 287–293. | https://doi.org/10.1016/j.procs.2018.04.041 ; https://ir.cwi.nl/pub/27915/27915.pdf | PT |
| Li Y., Chen S., Jin Y. (2026). Calibrating demand models versus adjusting OD matrices with traffic counts: a controlled comparison. arXiv:2611.09678v1 (preprint). | https://arxiv.org/abs/2611.09678 | PT, bez recenzji |
| Manout O., Bonnel P. (2019). The impact of ignoring intrazonal trips in assignment models: a stochastic approach. *Transportation* 46(6), 2397–2417. | https://doi.org/10.1007/s11116-018-9951-y ; https://ideas.repec.org/p/hal/journl/halshs-02125791.html | RA |
| Manout O., Bonnel P., Pacull F. (2021). Spatial aggregation issues in traffic assignment models. *Networks and Spatial Economics* 21(1), 1–29. | https://doi.org/10.1007/s11067-020-09505-6 ; https://ideas.repec.org/a/kap/netspa/v21y2021i1d10.1007_s11067-020-09505-6.html | RA |
| Marzano V., Papola A., Simonelli F. (2007). Investigating the reliability of the o-d matrix correction procedure using traffic counts. TRISTAN VI (materiały konferencyjne). | https://tristanconference.org/system/tristan-vi/cd-content/Papers/123Marzano.pdf | PT |
| Marzano V., Papola A., Simonelli F. (2009). Limits and perspectives of effective O–D matrix correction using traffic counts. *Transportation Research Part C* 17(2), 120–132. | https://doi.org/10.1016/j.trc.2008.09.001 | RA, DOI ✓ (pełny tekst za paywallem) |
| Noriega Y., Florian M. (2009). Some enhancements of the gradient method for O-D matrix adjustment. CIRRELT-2009-04, Montréal. | https://www.cirrelt.ca/DocumentsTravail/CIRRELT-2009-04.pdf | PT |
| Papola A., Marzano V. (2006). How can we trust in the o-d matrix correction procedure using traffic counts? Proc. ETC 2006, Strasbourg. | — | N (znane z Marzano 2007) |
| Qian Z. (S.), Zhang H.M. (2012). On centroid connectors in static traffic assignment: their effects on flow patterns and how to optimize their selections. *Transportation Research Part B* 46(10), 1489–1503. | https://doi.org/10.1016/j.trb.2012.07.006 ; https://ideas.repec.org/a/eee/transb/v46y2012i10p1489-1503.html | RA |
| Saifuzzaman M. (2019). Static OD adjustment: the impact of weight function and gradient descent iterations. Aimsun Technical Note. | https://www.aimsun.com/technical-notes/static-od-adjustment/ | PT, źródło przemysłowe |
| Spiess H. (1990). A gradient approach for the O-D matrix adjustment problem. Publication 693, Centre de recherche sur les transports, Université de Montréal. | strona autora niedostępna (wygasły certyfikat TLS) | N; opis wg Noriega, Florian (2009) |
| Van Zuylen H.J., Willumsen L.G. (1980). The most likely trip matrix estimated from traffic counts. *Transportation Research Part B* 14(3), 281–293. | PII 0191-2615(80)90008-9 ; https://ideas.repec.org/a/eee/transb/v14y1980i3p281-293.html | RA |
| Yang H., Iida Y., Sasaki T. (1991). An analysis of the reliability of an origin-destination trip matrix estimated from traffic counts. *Transportation Research Part B* 25(5), 351–363. | https://doi.org/10.1016/0191-2615(91)90028-H ; https://ideas.repec.org/a/eee/transb/v25y1991i5p351-363.html | RA, DOI ✓ |
| Yang H., Zhou J. (1998). Optimal traffic counting locations for origin–destination matrix estimation. *Transportation Research Part B* 32(2), 109–126. | https://doi.org/10.1016/S0191-2615(97)00016-7 ; https://ideas.repec.org/a/eee/transb/v32y1998i2p109-126.html | RA, DOI ✓; reguły przez Koch i in. (2018) |
| Yao Y., Rosasco L., Caponnetto A. (2007). On early stopping in gradient descent learning. *Constructive Approximation* 26, 289–315. | https://doi.org/10.1007/s00365-006-0663-2 ; https://yao-lab.github.io/publications/YaoCapRos07_EarlyStop.pdf | PT |

Nie udało się otworzyć: oryginału Spiessa (1990), pełnych tekstów Yanga i in. (1991), Yanga i Zhou (1998), Chang i in. (2002), Qian i Zhang (2012) oraz Manout i in. (paywall); przeglądu Abrahamssona (IIASA 1998, blokada botów). Liczby z tych prac nie są tu podawane poza abstraktami.
