# Czym i po co podróżują mieszkańcy Łodzi

Skrypt: `reports/podzial_zadan/wykresy.py`. Podróż = jedno przemieszczenie z celem (dom–praca i praca–dom to dwie podróże). Dzień: typowy dzień roboczy.

## Podział modalny
![podział modalny](podzial_modalny.png)

**Jak czytać wykres:** jeden pasek = jedno badanie, szerokość = % podróży, kolor = środek transportu. Badania 1995, 2013 i 2015 nie dzielą aut na kierowcę i pasażera. Metody i obszary są różne, więc to nie jest czysty trend. Dolny pasek to ZAŁOŻENIE do kalibracji. Rok 2014 pominięty, bo ankietowani wskazywali wszystkie środki użyte w jednej podróży (suma 112%).

### Badania w Łodzi

| rok | badanie | próba | komunikacja | samochód | pieszo | rower | podróże/os. | uwagi |
|---|---|---|---|---|---|---|---|---|
| 1995 | „Badanie zachowań komunikacyjnych mieszkańców Łodzi 1995”, red. W. Suchorzewski, UMŁ 1996 | 10 242 os., 20 818 podróży | 52% | 20% | 27% | 1% | 2,13 | wiek powyżej 7 lat |
| 2007 | „Aktualizacja studium systemu komunikacyjnego”, BPRW dla ZDiT | model ruchu, bez ankiety | 49,7% | 50,3% | – | – | – | tylko podróże **niepiesze** |
| 2013 | „Aktualizacja studium systemu transportowego”, BPRW dla ZDiT, ankieta GfK Polonia | 1 156 wywiadów, podróże 1 043 os. | 45,5% | 24,6% | 27,4% | 1,8% | 2,4 | wiek 6+, inne 0,7% |
| 2014 | „Analiza i optymalizacja systemu transportowego”, SITK RP / IMS / VIA VISTULA dla ZDiT | 2 045 os., 4 442 podróże | 40% | 30% | 39% | 3% (z motocyklem) | 2,2 | wielokrotny wybór; remont trasy W–Z |
| 2015 | GUS, pilotaż zachowań komunikacyjnych, podpróba Łodzi | 429 os., 1 485 podróży (65% w dni powszednie) | **41,7%** (35,1 miejska + 4,3 podmiejska + 2,3 kolej) | 42,1% | 10,8% | 3,9% | 2,2 | wiek 16+, mała próba |
| 2021 | badanie UŁ, dzień roboczy | 6 118 os. | 16,0% | 70,7% (kierowca 65,18 + pasażer 5,49) | 10,8% | 1,35% | 1,37 | wiek 13+, pandemia |

Wiersze 1995–2015: Wójcik 2020, rozdz. 5.2–5.6 (opis badań, nie same raporty). Wiersz 2021: MGR 31(1), tab. 3.

**Co z tego wynika dla modelu:**

- Udział komunikacji spada z 52% (1995) do ok. 42% (2015), a potem jest skok do 16% (2021). Część skoku to metoda i pandemia; ankieta CATI z 2022 r. (500 os.) daje między jesienią 2019 a 2022 tylko −2,6 pp komunikacji i +2,6 pp auta. Pytała jednak o zachowania z pamięci, więc to wskazówka, nie dowód.
- Cel S2 (decyzja D16: kierowca 46, pasażer 12, komunikacja 20, pieszo 16, rower 6) leży między badaniami z 2015 i 2021: komunikacja 42% i 16%, auto 42% i 71%. To ZAŁOŻENIE, nie pomiar. Wariant z 10% komunikacji (GUS, województwo) odrzucony.
- Ruchliwość w badaniach Łodzi z lat 1995–2015 to 2,1–2,4 podróży na osobę. Model przyjmuje 1,84 (województwo, GUS 2024), więc liczba podróży może być zaniżona, o ile definicje podróży są porównywalne (nie sprawdzono).
- Niedziela 2021: auto 70,6% jak w dzień roboczy, ale pasażer 16,0% zamiast 5,5%, komunikacja miejska 7,9% zamiast 15,4%. Ważne dopiero przy modelu weekendu.

**Czego nie używać jako podziału modalnego:** SUMP ŁOM 2024, wykres 2 (wskazania wielokrotne, cały ŁOM, tylko praca i nauka); badanie jakości życia 2012 (częstotliwość używania środków).

## Skąd bierze się ok. 1,18 mln podróży
![skąd podróże](skad_podroze.png)

637 385 mieszkańców od 6 lat × 1,844 podróży (3 958 088 podróży / 2 146 153 osoby w województwie) = 1,176 mln. ZAŁOŻENIE: Łódź ma ruchliwość i cele jak całe województwo.

**Jak czytać wykres:** trzy górne paski dzielą tę samą liczbę podróży według celu, środka transportu i obecności w modelu. Granice pasków nie łączą się w pionie. Dolny pasek liczy pojazdy w całym modelu, także spoza Łodzi.

| grupa w modelu (plany 10% × 10) | przejazdy/dobę |
|---|---|
| mieszkańcy: praca i powrót (Łódź 312,2 tys., poza miasto 27,3 tys.) | 339,5 tys. |
| mieszkańcy: zakupy, podwożenie, rekreacja, zdrowie, odwiedziny, usługi i powrót | 187,2 tys. |
| **mieszkańcy razem (45% z 1,18 mln; GUS: kierowcy 48%)** | **526,7 tys.** |
| przyjeżdżający do pracy | 71,3 tys. |
| tło lekkie | 445,4 tys. |
| ciężarowe | 65,4 tys. |

Wcześniejsze „ok. 500 tys., 43%” pomijało dojazdy z Łodzi do pracy poza miastem.

Do sprawdzenia w A1: model ma 170 tys. przejazdów autem do pracy wobec 217 tys. podróży dom–praca wszystkimi środkami wg GUS (po przeskalowaniu), czyli 78%. `car_share` to 65%. Albo dojazdów jest za dużo, albo Łódź pracuje i dojeżdża inaczej niż województwo.

Źródła:

- [Wójcik 2020, „Determinanty zachowań transportowych mieszkańców Łodzi”](https://doi.org/10.18778/8220-026-3), WUŁ, rozdz. 5: badania 1995, 2007, 2013, 2014, 2015.
- [Wiśniewski i in. 2023, MGR 31(1)](https://doi.org/10.2478/mgr-2023-0002), tab. 3: rok 2021. Artykuł datuje pierwsze badanie na 1994; według Wójcika przeprowadzono je w październiku 1995, a rok 1995 podaje też artykuł z 2024 r. (tab. 1).
- [„Changes to the Transport Behaviour of Inhabitants of a Large City Due the Pandemic”, Sustainability 2024, 16(6), 2568](https://www.mdpi.com/2071-1050/16/6/2568): zmiana 2019–2022.
- GUS Mobilność 2024 (tabl. 4, 9, 10, 13).
- Przegląd badań przygotowany przez użytkownika (2026-12-13), liczby sprawdzone w powyższych źródłach.
