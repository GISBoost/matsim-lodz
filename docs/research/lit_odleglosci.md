# Długość podróży do miejsc aktywności: jak robi to model i co mówi literatura

Data: 2026-12-14. Pytanie użytkownika: czy mieszkańcy trafiają do celów grawitacyjnie, czy losowo.

## 1. Jak jest w modelu (`pipeline/day_plans.py`)

Ani czysta grawitacja, ani czysty los. Osoba dostaje wzorzec dnia z francuskiej ankiety EMP 2019, a z nim czas każdej podróży. Czas × założona prędkość trybu = **odległość docelowa**. Cel losowany jest z wagą `atrakcyjność × jądro log-normalne wokół odległości docelowej` (σ = 0,3; szkoły 0,5). Bliższy cel nie jest więc lepszy: najlepszy jest ten w zadanej odległości.

| cel | atrakcyjność | od czego liczona odległość |
|---|---|---|
| praca | powierzchnia budynków pracy | poprzednie miejsce, czas z EMP; potem stałe dla osoby |
| szkoła, uczelnia | liczba uczniów, twarda pojemność | dom, czas z EMP, σ = 0,5; gdy brak miejsc: najbliższa wolna |
| zakupy | sklepy OSM (32% centra i supermarkety, 68% pozostałe) | poprzednie miejsce, czas z EMP |
| usługi, zdrowie, rekreacja, odwiedziny, podwożenie | powierzchnia budynków BDOT o danej funkcji | poprzednie miejsce, czas z EMP |

Inne grupy: dojeżdżający spoza Łodzi i wyjeżdżający mają gminę z macierzy GUS, a budynek losowany powierzchnią, bez odległości. Tło ma wzorzec grawitacyjny `exp(−t/τ)` poprawiany licznikami. W starej bazie (N1) praca mieszkańców była losowana powierzchnią, bez odległości.

## 2. Co mówi literatura

W polskich modelach miast standardem jest **grawitacja z osobną funkcją oporu dla każdej motywacji**: `f(L) = a · L^b · exp(c·L)`, L w km (Rudnicki 2014, wzory 9–10).

| miasto, rok badań | dom–praca b / c | dom–nauka b / c | dom–inne b / c |
|---|---|---|---|
| **Łódź 2000** (tab. 4) | −0,76 / −0,046 | −1,27 / −0,18 | −0,74 / −0,23 |
| Kraków 2003 (tab. 3) | 0 / −0,17 | −0,40 / −0,23 | −0,85 / −0,22 |
| aglomeracja poznańska 2013 (tab. 5) | −0,069 / −0,17 | szkoła −0,50 / −0,23 | zakupy −0,89 / −0,36; rozrywka −1,11 / −0,079 |
| Szczecin 2010 (tab. 6, tylko kierunek z domu) | −0,39 / −0,12 | nie przepisano | nie przepisano |

- Opór odległości jest najsłabszy dla pracy, silniejszy dla podróży fakultatywnych (Rudnicki 2014, wnioski). W Łodzi najsilniejszy dla nauki.
- Opór dla pracy jest w Łodzi i Szczecinie wyraźnie większy niż w Krakowie i Poznaniu (rys. 5), czyli łodzianie rzadziej jeżdżą daleko do pracy. Autor podaje 4–6 km jako najczęstsze długości podróży.
- Parametry Krakowa potwierdza drugie źródło: Faron 2013, tab. 4.3 (b = 5800 m dla pracy, czyli 1/5,8 km = 0,17).
- Za granicą podobnie: Iacono, Krizek i El-Geneidy 2008 (Minnesota) szacują osobne krzywe zaniku dla trybów i celów.
- Dla planów agentowych: Hörl i Axhausen 2021 dobierają cele pośrednie tak, by zachować rozkład odległości z ankiety. Nasz sposób jest pokrewny, ale odległości pochodzą u nas z francuskich czasów i założonej prędkości, a nie z pomiaru.

## 3. Sprawdzenie na naszych danych

Te same domy i cele, średnia w linii prostej dla podróży z domu [km], w nawiasie udział podróży dłuższych niż 8 km. Skrypt: `reports/A5_tlo/grawitacja_literatura.py`.

| cel | model (A1b) | losowe parowanie | funkcja Łódź 2000 | funkcja Kraków 2003 |
|---|---|---|---|---|
| praca | 7,6 (48%) | 7,1 | **5,4 (23%)** | 5,2 (19%) |
| nauka | 5,7 (20%) | 7,0 | 3,2 (9%) | 4,2 (11%) |
| zakupy | 4,4 (14%) | 5,9 | 2,7 (3%) | 2,6 (3%) |
| usługi | 5,4 (26%) | 5,8 | 2,9 (3%) | 2,8 (3%) |
| rekreacja | 6,1 (27%) | 6,4 | 3,3 (7%) | 3,3 (6%) |
| odwiedziny | 7,0 (37%) | 7,0 | 3,6 (9%) | 3,5 (9%) |
| zdrowie | 6,4 (30%) | 6,4 | 3,3 (6%) | 3,3 (5%) |
| podwożenie | 4,1 (14%) | 6,0 | 2,7 (3%) | 2,5 (3%) |

**Wniosek:** praca, odwiedziny, zdrowie, usługi i rekreacja są w modelu praktycznie tak daleko jak przy losowaniu. Z funkcją dla Łodzi podróże do pracy byłyby krótsze o ok. 30%, a pozostałe o 35–50%. Dla pracy wszystkie cztery miasta dają prawie to samo (5,1–5,4 km).

## 4. Ograniczenia

- Parametry Łodzi pochodzą z badań z 2000 r. (Studium systemu komunikacyjnego, BPRW 2001). Znam je z drugiej ręki, oryginału nie widziałem. Od tego czasu wzrosła liczba aut, więc opór odległości mógł spaść.
- Rudnicki nie podaje przy tabeli dla Łodzi, czy funkcja obejmuje podróże piesze.
- Moje ZAŁOŻENIA w sprawdzeniu: droga = linia prosta × 1,35, najmniejsza odległość 0,5 km (przy 1 km wynik zmienia się o 0,1–0,3 km), zachowana liczba podróży do każdego celu (więzy po obu stronach) także dla celów fakultatywnych.
- Średnich długości z GUS 2015 (łódzkie, dni powszednie: 10,5 km, auto 13,0 km) nie porównuję: obejmują całe województwo i wyjazdy poza gminę.
- Krzywych z Minnesoty nie użyto liczbowo: inna struktura miasta, jednostki i normalizacja.

## 5. Propozycja (do decyzji, nic nie zmieniono)

Zachować wzorce dnia i godziny z EMP, a odległość wziąć z polskiej funkcji oporu: waga celu = `atrakcyjność × L^b · exp(c·L)` osobno dla pracy, nauki i pozostałych. Kontrola bez dopasowania: rozkład czasu podróży wobec GUS tabl. 11 i liczniki. Otwarte: jak połączyć krótsze cele z trybem z EMP, żeby długie wzorce „autem” nie zamieniły się w spacery.
Po zmianie plany mają inne długości, więc trzeba powtórzyć A4 (stałe trybów) i A5 (tło).

## Źródła

- Rudnicki A. (2014), Porównanie modeli podróży dla wybranych dużych polskich miast, Zeszyty Naukowo-Techniczne SITK 1(103): [PDF](https://yadda.icm.edu.pl/baztech/element/bwmeta1.element.baztech-aac91a9d-5884-42c7-93d3-01bfd339fcdc/c/rudnicki_porowanie_103_2014.pdf)
- Faron A. (2013), praca doktorska, Politechnika Krakowska, s. 65: [PDF](https://repozytorium.biblos.pk.edu.pl/redo/resources/26320/file/suwFiles/FaronA_WplywWybranych.pdf)
- GUS (2015), pilotaż badania zachowań komunikacyjnych: [PDF](https://stat.gov.pl/download/gfx/portalinformacyjny/pl/defaultstronaopisowa/5851/1/1/raport_koncowy_badanie_pilotazowe_zachowan_komunikacyjnych.pdf)
- Iacono M., Krizek K., El-Geneidy A. (2008), MN/RC 2008-11: [raport](https://conservancy.umn.edu/handle/11299/151329)
- Hörl S., Axhausen K. W. (2021), secondary location assignment (tylko opis z wyszukiwarki): [ETH](https://research-collection.ethz.ch/handle/20.500.11850/508284)
