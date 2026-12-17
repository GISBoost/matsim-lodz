# A1h: ciężarówki w mieście (2026-12-17)

Punkt wyjścia ([mapy.md](mapy/mapy.md)): ciężkie w Łodzi to w modelu 0,70 mapy akustycznej 2018, a w sektorze północnym 0,46.

## 1. Skąd biorą się ciężkie w modelu

Estymacja ciężkich (`a1c_c4_heavy`, w a1g bez zmian; powtórzona jako `output/a1i_od/k2_od_a1i_heavy_in.json`) ma skale grup NNLS: tranzyt 155, **granica 0**, gminy ŁOM 7, Łódź heks–heks 10,9. Wynik:
- 39,6 tys. przejazdów/dobę to tranzyt (wjazd → wyjazd);
- 22,9 tys. to ruch między gminami i heksami;
- **0** to ciężarówki z zewnątrz do celów w Łodzi albo w gminach.

Liczniki dopasowania leżą głównie na drogach zamiejskich, a tam tranzyt i grupa „granica” obciążają te same odcinki. NNLS wybiera tranzyt, bo przy tych licznikach daje on mniejszy błąd.

W mieście ciężki ruch modelu to w 22% autobusy z rozkładu ZDiT. Model / mapa 2018 (ciężarówki + autobusy, seed 4711):

| sektor | model / mapa 2018 | udział autobusów w modelu |
|---|---|---|
| E | 0,96 | 9% |
| S | 0,72 | 22% |
| W | 0,66 | 27% |
| N | 0,46 | 37% |
| cała Łódź | 0,70 | 22% |

Na północy największy brak ciężkich jest na Zgierskiej (0,31), Inflanckiej (0,22), Sikorskiego (0,18) i Łagiewnickiej (0,30).

## 2. Wariant D29 (`marg=split`, propozycja)

Pary przez kordon (tranzyt i granica) przyjmują prior przeskalowany IPF do kordonu GPR (D28). Podział między tranzyt a cele wewnątrz daje prior grawitacyjny, a NNLS skaluje tylko grupy wewnętrzne. Liczby z estymacji, bez runu:

| ciężkie, %RMSE (suma model / pomiar) | a1c_c4 (baza) | split |
|---|---|---|
| CV, wybór | 36,0 (τ 60, 1 it.) | 39,9 (τ 120, 2 it.) |
| dopasowanie GPR | 18,4 (0,97) | 20,0 (0,98) |
| dopasowanie SMH | 60,5 (0,73) | 54,8 (0,77) |
| walidacja GPR | 28,8 (0,94) | **22,5** (0,98) |
| walidacja SMH | 35,8 (0,96) | **39,7** (0,89) |
| tranzyt / granica / wewnętrzne, tys./dobę | 39,6 / 0 / 22,9 | 29,7 / 18,5 / 11,2 |

Wynik jest mieszany: walidacja GPR poprawia się o 6 pp, walidacja SMH pogarsza o 4 pp, CV pogarsza o 4 pp. Wariant przesuwa ciężkie z tranzytu i ruchu wewnętrznego na relacje kordon → cel. Nie dociąża miasta na punktach SMH (0,73 → 0,77). Na S14c (91859, 91860) daje za dużo: 1,33.

## 3. Czy mapa 2018 nadaje się na cel dla ciężkich w mieście

Ciężkie z mapy 2018 i z pomiarów w tych samych miejscach (najbliższy przekrój mapy, < 150 m):

| porównanie | n | mapa / pomiar SDR | mapa / pomiar ciężkie |
|---|---|---|---|
| SMH 2022 (kat. 2 + 3, z autobusami) | 28 | 1,13 | 1,09 na sumie, **0,05–3,15** na punktach |

- Na sumie mapa i SMH się zgadzają, ale na pojedynczych punktach rozrzut ciężkich jest bardzo duży. PD13 3,15, PD6 2,37, PD10 2,12; Retkinia PD26 0,05, PD27 0,11, PD18 0,25.
- **Retkinia odwrotnie, niż zakładałem w kroku 3:** w 2018 mapa ma tam mało ciężkich (160 na PD26), a SMH 2022 dużo (3 165). Duży ciężki ruch na Retkinii był więc w maju 2022, a nie wcześniej. Pasuje to do budowy S14 Lublinek–Aleksandrów (2019–2022) obok Retkinii, ale to hipoteza bez dowodu.
- **Stara DK91 Emilia – Zgierz – Łódź (dziś DW488), ciężkie bez autobusów** (GPR 2015 / 2020-21 / 2025): Emilia–Zgierz 2 483 / 797 / 827, Zgierz–granica Łodzi 2 474 / 548 / 452. Ciężarówki zeszły z tej trasy przed 2020 rokiem, prawdopodobnie po otwarciu A1 w 2016. Mapa 2018 daje na Zgierskiej średnio około 2 000 ciężkich na przekrój, a GPR 2020 na granicy miasta na tej samej drodze 548 (+241 autobusów). Ciężkie z mapy 2018 na północy są więc albo zawyżone, albo zawierają ruch, który na granicy miasta nie występuje.

## Wnioski

1. Brak relacji kordon → cel w ciężkich (skala grupy „granica” = 0) to realna luka metody. Wariant `split` ją wypełnia, ale na licznikach nie daje jednoznacznej poprawy. Bez runu nie widać, czy dociąży ulice miasta.
2. Deficyt ciężkich w mieście (0,70) mierzony mapą 2018 jest niepewny. Ciężkie mapy na pojedynczych punktach różnią się od SMH 2022 nawet 3× w obie strony, a na północy przeczą GPR 2020 na granicy miasta. Wiarygodniejszy cel to SMH 2022, a na nim estymacja ma sumę 0,73 (dopasowanie) i 0,96 (walidacja).
3. Mapy 2018 nie warto używać do strojenia ciężkich. Zostaje jako rząd wielkości.

## GUS: bilans przewozów ładunków w łódzkiem (2025)

Źródło: GUS, „Transport – wyniki działalności w 2025 r.”, dział 3, tablice 40, 42, 49–51. Badanie obejmuje tylko pojazdy zarejestrowane w Polsce.

| Wielkość | Wartość |
|---|---|
| Nadano w łódzkiem | 95,1 mln t/rok (wewnątrz woj. 45,1; do innych woj. 44,9; za granicę 5,1) |
| Przyjęto w łódzkiem | 100,9 mln t/rok (z innych woj. 50,2; z zagranicy 5,6) |
| Śr. odległość przewozu wewnątrz woj. | 38,5 km (1 736 mln t·km / 45,1 mln t) |
| Śr. ładunek na jazdę ładowną (Polska) | 16,3 t (408 mld t·km / 25,1 mld wozokm ładownych) |
| Puste przebiegi (Polska, krajowe) | 50% wozokm ładownych |

Przeliczenie na końce jazd w województwie:

- jazdy ładowne: (95,1 + 100,9) mln t / 16,3 t = 12,0 mln końców jazd na rok;
- na dzień: 33 tys. (÷ 365) albo 48 tys. (÷ 250 dni roboczych);
- z pustymi jazdami (× 1,5, ZAŁOŻENIE: liczba pustych jazd proporcjonalna do pustych wozokm): 49–72 tys. końców jazd na dzień.

Model (macierz `split`, 100%) ma 40,8 tys. końców jazd ciężkich na dzień w obszarze (2 × 11,2 tys. wewnętrznych + 9,3 tys. wjazdów do celu + 9,1 tys. wyjazdów ze źródła). To 57–83% całego województwa. Udział Łodzi z ŁOM w województwie nie jest tu policzony, więc z tej liczby wynika tylko rząd wielkości: model nie ma za mało końców jazd ciężkich w obszarze, raczej jest u górnej granicy.

Ograniczenia:

- GUS nie widzi pojazdów zagranicznych ani jazd przez województwo, więc **nie kalibruje tranzytu** (29,7 tys. jazd w modelu). Do tranzytu zostaje GPR.
- Dane są w tonach. Przeliczenie na jazdy zależy od średniego ładunku z całej Polski.
- Brak podziału na powiaty i gminy. Rozkładu końców jazd w obszarze to nie poprawi.
- Klasa heavy w modelu obejmuje też autobusy i ciągniki rolnicze. W GUS ich nie ma.

Wniosek: GUS potwierdza rząd wielkości ruchu ciężkiego z końcem w obszarze. Nie daje celu do kalibracji tranzytu ani rozkładu przestrzennego.

Źródła: GPR 2020/21 SDRR DK i DW (`data/raw/g5/gpr2020/`, `data/manifest.csv`), GPR 2015 (projekt Kutno), GPR 2025, SMH 2022, mapa 2018 (`docs/ZRODLA.md`). Skrypty porównań są w notatkach sesji, a liczby estymacji w `output/a1i_od/`.
