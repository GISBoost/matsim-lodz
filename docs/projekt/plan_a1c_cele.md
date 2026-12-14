# Plan A1c: cele podróży wg funkcji odległości dla Łodzi (PROPOZYCJA, do akceptacji)

Data: 2026-12-14. Podstawa: [lit_odleglosci.md](../research/lit_odleglosci.md), [a5.md](../../reports/A5_tlo/a5.md). Niczego jeszcze nie zmieniono w `day_plans.py`.

## 1. Cel

Mieszkańcy wybierają cele tym rzadziej, im są dalej, z osobną funkcją dla pracy, nauki i pozostałych celów. Z ankiety EMP zostaje to, co o dniu mówi dobrze: kolejność aktywności, godziny, liczba podróży. Odległość przestaje pochodzić z francuskiego czasu podróży.

## 2. Co pokazał prototyp

Przelosowane cele w gotowych planach 10% (`reports/A5_tlo/prototyp_cele.py`). Czas i tryb każdej podróży wzięto z podróży o tej samej długości w symulacji S2, czyli z obecnymi korkami i stałymi.

| | teraz | funkcja Łódź 2000 | GUS tabl. 11 (województwo) |
|---|---|---|---|
| średnia długość w linii prostej | 6,0 km | 3,8 km | brak |
| do pracy (od poprzedniego miejsca) | 7,5 km | 5,2 km | brak |
| podróże > 40 min | 32,7% | **17,6%** | **16,9%** |
| odchyłka rozkładu czasu od GUS (TV) | 0,235 | **0,112** | 0 |
| kilometry autem / dobę, przed nowym dopasowaniem trybów | 5,2 mln | 3,2 mln | brak |

Czasu z GUS nie użyto do ustalenia funkcji, więc to niezależne potwierdzenie kierunku zmiany. Nie jest dowodem dla samej Łodzi.

## 3. Metoda

1. Waga celu: `A · L^b · exp(c·L)`, L = linia prosta × 1,35, najmniej 0,5 km (ZAŁOŻENIA, warianty 1,25–1,45 i 1 km).

| podróż | b | c | L liczone od | atrakcyjność A |
|---|---|---|---|---|
| praca | −0,76 | −0,046 | domu | powierzchnia budynków pracy, **z wyrównaniem liczby miejsc** (więzy po obu stronach) |
| szkoła, uczelnia | −1,27 | −0,18 | domu | uczniowie wg SIO, twarda pojemność jak dziś |
| pozostałe z domu | −0,74 | −0,23 | domu | jak dziś (sklepy OSM, BDOT) |
| pozostałe nie z domu | −0,90 | −0,11 | poprzedniego miejsca | jak dziś |

2. Wyrównanie w pracy jest potrzebne, bo inaczej miejsca w centrum byłyby nadmiernie oblegane. W prototypie skraca to dojazd mniej: 5,2 km z więzami, 4,8 bez.
3. „Kotwicy domu” (cel po drodze do domu) nie dodaję: zmienia średnią tylko o 0,1 km.
4. Tryb startowy: jak dziś z EMP, skorygowany o nową odległość (`pick_mode`). Ostatecznie decyduje A4.
5. Przyjeżdżający, wyjeżdżający, tło i ciężkie: bez zmian.

## 4. Pliki

| plik | zmiana |
|---|---|
| `pipeline/day_plans.py` | druga metoda wyboru w `Pool`, wyrównanie dla pracy, ta sama funkcja w przydziale szkół |
| `config/lodz.toml` | `day_dest = "emp_time"` (domyślnie, plany A1b bajt w bajt) albo `"gravity"`, parametry ze źródłem |
| `pipeline/validate_day_plans.py` | średnie długości wg celu obok wartości oczekiwanych |
| wyniki | nowe pliki `plans_a1c_*`, `background_od_a1c_*`; nic nie jest nadpisywane |

## 5. Etapy i bramki

| etap | co | warunek przejścia | koszt |
|---|---|---|---|
| C1 | kod + plany 1% i 10% | `emp_time` daje identyczny sha256; średnia do pracy 5,2 km ± 5%; ruchliwość i pary celów jak w A1b; korelacja szkół z SIO nie gorsza niż w A1b (SP 0,93, PP 0,96) | ok. 1 h lokalnie |
| C2 | test 2 iteracji, potem run 10% × 50 it. ze starymi stałymi, 1 seed | rozkład czasu bliżej GUS niż 0,235; mniej niż 15 punktów przekroczonych bez tła; **mediana model/pomiar na mapie 2018 nie spada poniżej bazy N1 (0,85)** | ok. 1 h GHA |
| C3 | stałe trybów od nowa (cel S2, start od stałych z A4) | ±1 pp w 2 seedach | 4–8 rund × 45 min + kontrola, ok. 4–7 h GHA (noc) |
| C4 | nowe tło w dwóch wariantach: bez atlasu i z atlasem P-64 (D18), run 2 seedów każdy | `od_warnings` bez flag; walidacja nie gorsza niż N1 ponad rozrzut seedów | ok. 2 h |
| C5 | raport i decyzja o bazie (zamiast A6 na obecnych planach) | decyzja użytkownika | – |

Po C2 zatrzymuję się i pokazuję wynik. Każdy push i upload za osobną zgodą.

## 6. Ryzyka

| ryzyko | co robimy |
|---|---|
| **Za mało aut w mieście.** Kilometry autem mogą spaść poniżej bazy N1 (4,4 mln), a ona już zaniża mapę 2018 (0,85) | bramka C2; nie podkręcamy potem popytu pod liczniki |
| Parametry z 2000 r.; od tego czasu podróże mogły się wydłużyć | wariant z parametrami Krakowa 2003 w C1, opis jako ograniczenie; wymiana po Łódzkim Badaniu Ruchu (A7) |
| Nie wiadomo, czy funkcja dla Łodzi obejmuje podróże piesze | udział podróży < 1 km w raporcie (prototyp: 21% wobec 13% teraz) |
| Jedna funkcja dla podstawówek i uczelni | w C1 osobno średnie dla SP, PP i uczelni |
| Pokusa dobierania b i c pod liczniki | parametry tylko ze źródła, bez strojenia |

## 7. Decyzje użytkownika

1. Parametry bazowe: **Łódź 2000** (rekomendacja), wariant kontrolny Kraków 2003.
2. Praca z wyrównaniem liczby miejsc: **tak** (rekomendacja).
3. Zgoda na C1 (lokalnie). C2–C4 po kolejnych zgodach.
