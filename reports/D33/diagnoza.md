# D33: dlaczego r1D przeucza się na licznikach (S14 i DW482)

Dane: run r1D seed 4711 (`output/d32_r1D/…`), wybrane trasy z `output_plans`, skrypt `pipeline/who_passes.py`, wynik `who_passes_r1D.txt`. Natężenia = nogi przez odcinek (oba kierunki) × 10. Klasy wg prefiksu id: `t` tło lekkie, `h` ciężkie, `c` przyjeżdżający do Łodzi, `o` wyjeżdżający, `d` mieszkańcy Łodzi (plany dnia).

| Licznik | Odcinek | Zbiór | Pomiar SDR | Model | Udział `t` | Mieszkańcy Łodzi `d` |
|---|---|---|---|---|---|---|
| 91816 | S14 Retkinia–Lublinek | dopas. | 30 359 | 33 900 | 70% | 1 150 |
| 91827 | S14 Lublinek–Pabianice Płn. | walid. | 31 046 | 52 070 | 77% | 0 |
| 91859 | S14c Pabianice Płn.–Dobroń | walid. | 22 104 | 32 430 | 75% | 0 |
| 91860 | S14c Dobroń–Róża (S8) | walid. | 17 673 | 20 110 | 71% | 0 |
| 10122 | DW482 Łódź–Pabianice | dopas. | 14 089 | 15 500 | 87% | 0 |
| 10123 | DW482 Pabianice–Dobroń | dopas. | 11 511 | 11 570 | 96% | 0 |
| 10175 | DW482 Dobroń–Łask | walid. | 14 514 | 21 440 | 88% | 0 |
| 10112 | DW482 Łask (zach. od DW473) | walid. | 12 925 | 18 640 | 92% | 0 |
| 10125 | DW482 Łask (wsch. od DW473) | dopas. | 13 399 | 11 520 | 82% | 0 |

## Wnioski

1. **Ruch na południowym zachodzie to prawie w całości macierz tła.** Agentami są tylko mieszkańcy Łodzi (`d`) i dojazdy do/z Łodzi (`c`, `o`). Ruch własny Pabianic, Konstantynowa, Zgierza, Łasku (podróże bez końca w Łodzi) istnieje wyłącznie jako tło z ODME. Tło ma ok. 124 niewiadome na równanie (`docs/research/lit_odme.md` §1), więc na tych drogach model nie przewiduje ruchu, tylko interpoluje liczniki dopasowania. Dlatego liczniki dopasowania (91816, 10122, 10123) się zgadzają, a sąsiednie walidacyjne nie.
2. **Strefa graniczna `473;482 płd-zach` leży w środku Łasku**, 50 m od licznika walidacyjnego 10112, a jej waga pochodzi z tego licznika (przeciek walidacji do danych wejściowych; to samo 91822 A1 płn). Para B:483 ↔ B:473;482 (5 130/dobę) przejeżdża tylko przez 10112, stąd 10112 za wysoki (1,44), a sąsiedni 10125 za niski (0,86). Granica obszaru sieci (ŁOM + 3 km, D2) tnie miasto.
3. **S14 na południe od Lublinka:** nadwyżka 21 tys. to tło Łódź (H07, H15, H23) ↔ strefa S8;12, Łask (X51_41) i Pabianice (X52_42). Estymacja dosypała ruch na tych parach, żeby podnieść 91816 i 10122; nie ma licznika dopasowania między Lublinkiem a Pabianicami, który by to zatrzymał.

## Punkt odniesienia z literatury

- Open Berlin: agenci = cała populacja Berlina i Brandenburgii, kalibracja na podział zadań i rozkłady odległości z badań ankietowych, liczniki (400) do walidacji: SQV10k 0,78, R² 0,91 (`lit_kalibracja_matsim.md` 3.7). Rozprawa Rakowa: ruch komercyjny i zewnętrzny bez szczegółowych danych to największa trudność.
- Szwajcaria (Dib, Balac 2026, preprint): pełna populacja syntetyczna, GEH ≤ 5 73,5% przed i 84,4% po kalibracji liczników.
- TAG M3.1: ME nie może istotnie zmieniać macierzy wyjściowej (komórki R² > 0,95), liczniki do budowy macierzy, ograniczenia ME i walidacja raportowane osobno.
- Li i in. (2026, preprint): korekta komórek = najlepsze dopasowanie, najgorsza macierz; kalibracja kilku parametrów modelu popytu lepiej przenosi się na liczniki odłożone.
