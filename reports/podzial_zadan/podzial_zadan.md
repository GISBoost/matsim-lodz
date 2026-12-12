# Czym i po co podróżują mieszkańcy Łodzi

Skrypt: `reports/podzial_zadan/wykresy.py`. Podróż = jedno przemieszczenie z celem (dom–praca i praca–dom to dwie podróże). Dzień: typowy dzień roboczy.

## Podział modalny
![podział modalny](podzial_modalny.png)

**Jak czytać wykres:** jeden pasek = jedno badanie, szerokość = % podróży, kolor = środek transportu. Badania 1994 i 2013 nie dzielą aut na kierowcę i pasażera. Metody i obszary są różne, więc to nie jest czysty trend. Dolny pasek to ZAŁOŻENIE do kalibracji. Rok 2014 pominięty, bo udziały w artykule sumują się do 112%.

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

Źródła: GUS Mobilność 2024 (tabl. 4, 9, 10, 13); Wiśniewski i in. 2023, MGR 31(1), doi:10.2478/mgr-2023-0002.
