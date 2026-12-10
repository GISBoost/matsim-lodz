# Mapy hałasu Łodzi jako źródło natężeń (2018 i SMH 2022)

Data: 2026-12-10. Pliki: `data/raw/halas/` (wpisy w `data/manifest.csv`). Tylko liczby widoczne w dokumentach.

## Mapa akustyczna Łodzi 2018 (`mapa_akustyczna_2018.pdf`, konwersja markitdown)

Wykonawca AkustiX + LEMITOR (2018), metoda NMPB-Routes-96. Dokument pod oryginalnym URL BIP zwraca 404 (2026-12-10); kopia od użytkownika.

| Co | Treść | Gdzie |
|---|---|---|
| Źródło natężeń | „pomiary natężenia ruchu towarzyszące pomiarom hałasu” + pomiary ZDiT na 125 skrzyżowaniach; „dla pozostałych odcinków natężenie ruchu wyznaczono na podstawie analizy danych dostępnych dla przylegających ulic lub sąsiednich odcinków ulic oraz danych przyjętych w poprzedniej mapie akustycznej” | rozdz. 2.2.1, s. 24 |
| Prędkości `VLD…VCN` | Lekkie dzień i wieczór = prędkość dopuszczalna; noc: dopuszczalna, +10 km/h na drogach dwujezdniowych lub z ≥ 2 pasami na kierunek; ciężkie = przepisy. **Nie są pomiarem**, nie nadają się do kalibracji prędkości | s. 25–26 |
| Kalibracja | 30 punktów P01–P30 (tab. 14, współrzędne w PL-2000), różnice LAeq ≤ 3 dB; liczby pojazdów z pomiarów są w załączniku 2 na DVD, **niedostępnym** | rozdz. 6.1, s. 54–58 |
| Jednostki pól `LD CD LE CE LN CN` | **Nie podane w tekście.** NMPB liczy natężenie godzinowe w porze, więc przyjmujemy poj./h w porze (dzień 6–18, wieczór 18–22, noc 22–6) na odcinek linii warstwy. Sprawdzenie względem GPR w L4 | — |

Wniosek: warstwa 33 to zestaw wartości przypisanych do ciągów ulic z ok. 155 miejsc pomiaru (30 + 125) i interpolacji, stan 2018 (przed pandemią). Do walidacji rzędu wielkości (D5), nie do dopasowania.

## SMH 2022 Łódź, część opisowa (`smh2022_lodz_czesc_opisowa.pdf`, LEMITOR)

| Co | Treść | Gdzie |
|---|---|---|
| Tabela 3 | „Dobowe natężenie pojazdów na drogach głównych”, ulice > 3 mln poj./rok, od 71 154 poj./dobę (al. Piłsudskiego, Rokicińska) | s. 13 |
| Tabela 18 | Pomiary natężenia w 30 punktach PD1–PD30: kategorie 1, 2, 3, 4a, 4b, pora dnia 6–22 i nocy 22–6 | s. 34–35 |
| Geometria punktów | REST `WOSIR/MapaHalasu/MapServer/26`, 60 punktów z polem `PKT_NAME` | `smh2022_punkty_drogi.json` |

Kategorie CNOSSOS-EU: 1 lekkie, 2 średnie ciężkie, 3 ciężkie, 4a motorowery, 4b motocykle. W modelu: lekkie = 1 + 4a + 4b, ciężkie = 2 + 3 (jak GPR: dostawcze ≤ 3,5 t są w kat. 1).
