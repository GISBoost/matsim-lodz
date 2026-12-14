# Atlas Miasta Łodzi, plansza P-64: natężenia ruchu z 2009 r.

Źródło: [P-64](https://nowa.mapa.lodz.pl/wp-content/uploads/pdf/atlas_miasta_Lodzi/P-64.pdf), mapa 2 (Jażdżewska, Godula): pojazdy 7:30–8:30 w dzień powszedni, 2009 r.
Odczyt z PDF wektorowego: `pipeline/atlas_p64.py` (georeferencja z siatki, błąd średnio 4 m, maks. 11 m). 97 etykiet, 92 zgodne z klasą grubości linii z legendy; 5 nakładających się w centrum odrzucone.

## Wynik

![porównanie](porownanie.png)

Jak czytać wykres: punkt = odcinek ulicy; X = liczba z atlasu (godzina szczytu 2009), Y = natężenie dobowe z mapy akustycznej 2018; osie logarytmiczne; linia = funkcja przeliczająca. Skrypt: `porownanie.py`.

| przeliczenie 2009 (godzina) → 2018 (doba), 79 odcinków | %RMSE, sprawdzian leave-one-out |
|---|---|
| bez atlasu (jedna średnia dla wszystkich) | 63% |
| jeden mnożnik | 58% |
| funkcja potęgowa SDR = 87 · h^0,79 | **48%** |

| te same 70 odcinków, mapa 2018 = odniesienie | %RMSE |
|---|---|
| baza N1 | 41% |
| A5 | 51% |
| atlas po przeliczeniu | 46% |
| średnia geometryczna modelu i atlasu | 28–29% |

Atlas sam jest mniej więcej tak dokładny jak model, ale myli się gdzie indziej, więc niesie dodatkową informację.

## Ograniczenia

- Jedna godzina, 2009 r. (przed Trasą Górna i przebudową W-Z), metoda pomiaru nieopisana.
- Nie wiadomo, czy liczby to jeden kierunek, czy przekrój. Na 3 z 14 skrzyżowań suma wlotów jest nieparzysta, co nie pasuje do pełnych przekrojów.
- Funkcję przeliczającą dopasowano do mapy 2018. Gdyby atlas wszedł do estymacji tła, mapa 2018 nie byłaby już w pełni niezależną walidacją.
- Licencja atlasu nieznana: odczytane liczby zostają lokalnie, w repo jest tylko skrypt.

## Użycie w C4 (D18)

`background_od.py extra=scenarios/lodz/validation/atlas2009_cel.csv extra_w=…`: 76 przekrojów jako słabszy cel obok liczników GPR i SMH. Przekrój z linkiem prawdziwego licznika (też walidacyjnego) jest pomijany. Bez `extra` macierz A5 wychodzi identyczna (sha256).

Próba na danych A5 (sama estymacja, bez symulacji), %RMSE:

| waga atlasu | walidacja krzyżowa (wybór wagi) | GPR walidacja | SMH walidacja |
|---|---|---|---|
| 0 (bez atlasu) | 49,6 | 31,2 | 61,6 |
| **0,1** | **49,0** | 27,7 | 60,2 |
| 0,25 | 49,9 | 29,0 | 60,0 |
| 0,5 | 51,0 | 32,9 | 59,7 |
| 1 | 52,1 | 36,2 | 61,0 |

Zysk jest mały (ok. 1 pp na SMH). Rozstrzyga run w C4.

## Reszta atlasu

Przejrzane: spis wszystkich plansz oraz teksty P-02, P-17, P-23, P-34, P-37, P-49. P-34 (komunikacja miejska) podaje **możliwości przewozowe** z 2001 r. (kursy × pojemność), nie liczbę pasażerów. P-17 (pracujący, 215 obrębów, 2001) i P-23 (handel, 2001) są starsze niż dane, których używamy. Nic więcej nie wchodzi do modelu.

## Metody z artykułu KWOM (Kaczorowski, Ułamek 2025)

| metoda | u nas |
|---|---|
| iterative proportional fitting (macierz O-D z pomiarów) | już jest: wyrównanie pracy i szkół w `day_plans.py` to ten sam algorytm, a korekta tła w `background_od.py` jest jego odmianą |
| tablica ortogonalna Taguchi L9 (4 parametry × 3 poziomy: 9 runów zamiast 81) | nie ma. Do stałych trybów nie pasuje: `asc.py` ma wzór na kierunek poprawki i zmienia 4 stałe naraz w 4–8 rundach. Pasuje do **analizy wrażliwości założeń** po C4 |

Kandydaci do L9: współczynnik krętości (1,25 / 1,35 / 1,45), minimalna odległość, przepustowość ulic miejskich, prędkość roweru. 9 runów 10% może iść równolegle na GHA. Ograniczenie: L9 z 4 parametrami nie rozdziela interakcji. Cel to zakres niepewności, nie strojenie pod liczniki.
