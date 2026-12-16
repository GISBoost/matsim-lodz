# Plan: czasy przejazdu i prędkości TomTom w modelu Łodzi (propozycja, 2026-12-16)

Prośba użytkownika 2026-12-16: sprawdzić, czy dane TomTom użyte w Kutnie (D22, D23 Kutna) przydadzą się w Łodzi, pilnować budżetu zapytań, sprawdzić MCP TomTom i Google. HERE zablokowane (brak dostępu do panelu).

## 1. Co już jest

| | Kutno | Łódź dziś |
|---|---|---|
| prędkości swobodne | `f_g` per grupa dróg dopasowane do TomTom `historic` (D23 Kutna) | te same `f_g` przyjęte jako ZAŁOŻENIE (D7), **niesprawdzone w dużym mieście** |
| czasy tras | 30 par, kryterium TAG 15% / 1 min: 48–77% tras | brak walidacji czasów |
| profil godzinowy | — | spowolnienie autobusów ZDiT (RT): szczyt 7 h, model 8 h (przegląd 2026-12-16) |
| narzędzie | `pipeline/traffic_providers.py` (wariant A: odpowiedzi tylko w pamięci, licznik zapytań z logu, `--test`) | brak |
| zużycie | 1 627 zapytań (log Kutna), limit konta 2 500 non-tile / dobę | — |

## 2. Źródła i co z nich bierzemy

| źródło | dane | do czego w Łodzi | koszt |
|---|---|---|---|
| TomTom Routing `calculateRoute`, `departAt` w przyszły wtorek | czas swobodny (`noTrafficTravelTimeInSeconds`), typowy czas dla godziny (`historicTrafficTravelTimeInSeconds`), trasa | walidacja czasów tras modelu (TAG), profil godzinowy korytarzy, kontrola godzin wyjazdu D24 | 1 zapytanie = para × godzina |
| TomTom Flow Segment Data | `freeFlowSpeed` segmentu (stan z chwili zapytania, prędkość swobodna stała) | sprawdzenie `f_E` (główne w mieście) i `f_F` (lokalne w mieście) z Kutna | 1 zapytanie = segment |
| TomTom Traffic Index, Łódź 2025 (strona publiczna) | poziom zatłoczenia 72,8% (czas ≈ 1,73 × swobodny, średnio w ciągu dnia), 135 h straty / rok | jedna liczba kontrolna dla całego miasta: ten sam wskaźnik z eventów modelu | 0 zapytań |
| TomTom Maps MCP (zdalny `mcp.tomtom.com/maps`, preview; lub lokalny) | routing, incydenty, wyszukiwanie | **nie do zbierania danych**: brak licznika budżetu, odpowiedzi trafiają do kontekstu i transkryptu (pkt 11.4 regulaminu). Najwyżej pojedyncze sprawdzenia ręczne | jak API |
| TomTom Traffic Analytics MCP | Traffic Flow (klucz API), Area / Junction Analytics, Route Monitoring (klucz MOVE Portal, trial 30 dni) | Area Analytics dałoby statystyki dla obszaru, ale wymaga konta MOVE (trial): **poza zakresem bez decyzji użytkownika** | trial |
| Google Routes API / Maps Grounding Lite MCP (`compute_routes`) | czasy z ruchem | **nie teraz**: wymaga projektu Google Cloud z rozliczeniami, regulamin ogranicza przechowywanie treści, a regulamin TomTom (pkt 11.6.10) zabrania zestawiania TomTom z konkurencją. Jedno źródło na raz | konto + billing |

TomTom nie daje natężeń w darmowych API (liczniki pojazdów są tylko w płatnym MOVE / O/D Analysis), więc natężenia nadal kalibrujemy na GPR i SMH.

## 3. Wariant licencyjny (jak D22 Kutna, wariant A) i repo publiczne

- Odpowiedzi tylko w pamięci procesu: bez `data/raw`, bez cache na dysku.
- Do repo (publiczne `GISBoost/matsim-lodz`) trafiają tylko **agregaty**: ilorazy, MAPE, %RMSE, udział tras w kryterium TAG, ewentualne nowe `f_g`. Bez czasów i prędkości per trasa czy segment.
- Wykresy i mapy per obiekt tylko w `output/` (poza gitem).
- Log zapytań w repo bez klucza i bez treści odpowiedzi (jak w Kutnie).
- Klucz `TOMTOM_API_KEY` w `.env` (poza gitem).

## 4. Próbka i budżet (≤ 800 zapytań, jedna doba limitu konta)

| warstwa | co | zapytania |
|---|---|---|
| test | `--test` przed każdym przebiegiem | 10 |
| pary O-D | 45 par z nóg auta mieszkańców (3–15 km, TAG §4.3.3), warstwy: centrum, osiedla, wjazdy; okna 07:30, 12:30, 16:00 | 135 |
| korytarze | 8 korytarzy (radiale i trasa W–Z / obwodnica), godziny 6–21 co godzinę | 128 |
| segmenty | 60 segmentów E + 60 F + 20 A/B (Flow Segment Data), punkty w środku długich linków | 140 |
| rezerwa | powtórzenie po zmianie modelu (tylko pary i korytarze) | ≤ 300 |

Podział 2/3 analiza, 1/3 walidacja (jak D22 Kutna). Zestaw walidacji nie służy do wyboru korekt.

## 5. Kroki

1. **T0, bez zapytań:** poziom zatłoczenia całego miasta z eventów C4b (czas / czas swobodny, ważony pojazdokilometrami, średnio w dniu i w szczycie) wobec Traffic Index 72,8%.
2. **T1:** port `traffic_providers.py` i części `traffic_metrics.py` z Kutna (ścieżki Łodzi, ten sam wariant A, `BUDGET = 800`). Sonda modelu: czasy linków z eventów runu w oknach godzinowych (jak `predkosci_rt.py`). `selftest` na sztucznych odpowiedziach.
3. **T2, pobranie:** `--test`, potem jeden przebieg (≈ 400 zapytań).
4. **T3, raport:** czasy tras (iloraz, %RMSE, kryterium TAG) dla okien; `freeFlowSpeed` wobec `freespeed` per grupa E/F/A/B; profil godzinowy korytarzy TomTom wobec modelu wobec spowolnienia autobusów RT. Czy D24 przesuwa szczyt w dobrą stronę: tak, jeśli model a1d ma szczyt korytarzy o 7–8 h jak TomTom.
5. **T4, decyzja:** gdy `f_E` / `f_F` odbiegają ponad rozrzut (bootstrap po segmentach), propozycja nowych `f_g` dla Łodzi dopasowanych na zestawie analizy (jak D23 Kutna), wpis w DECISIONS, test 2 iteracji.

## 6. Kolejność względem łańcucha a1d (D24)

Zmiana `f_g` zmienia czasy aut, więc też wybór trybu i stałe ASC. **T0–T4 warto zrobić przed kalibracją ASC a1d**, żeby łańcuch (ASC 6–8 h na GHA, tło, run) liczyć raz. T1–T3 to kilka godzin pracy lokalnej i jeden przebieg zapytań.

## 7. Ryzyka

- TomTom `historic` to profil dostawcy, nie pomiar: nie nazywać go obserwacją.
- Linki MATSim są proste (2 punkty): kontrola segmentów odrzuca łuki (Kutno ERRORS 23); w Łodzi linki są krótsze, więc problem mniejszy.
- Różnice model–TomTom poniżej ok. 5% nie są wynikiem (małe n).
- Rozrzut per trasa w Kutnie 20–27% RMSPE: w Łodzi więcej par, ale też więcej skrzyżowań z sygnalizacją bez opóźnień w QSim.
