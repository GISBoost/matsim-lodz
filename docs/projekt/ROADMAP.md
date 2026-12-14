# Mapa projektu MATSim Łódź

Stan: 2026-12-12 (MVP 0.1 gotowe: L0–L7 i import PT; L8 kalibracja 10%: rundy 1–4 zrobione, [l8_runda3.md](../../reports/L8_kalibracja/l8_runda3.md); baza = sieć N1 + tło z CV; runda 4 [l8_runda4.md](../../reports/L8_kalibracja/l8_runda4.md): bez dalszych dopasowań do decyzji użytkownika). Zacznij od tego pliku. Decyzje: [DECISIONS.md](DECISIONS.md), dziennik: [PROGRESS.md](PROGRESS.md), błędy: [ERRORS.md](ERRORS.md), fakty: [FACT_CHECK.md](FACT_CHECK.md), źródła: [../ZRODLA.md](../ZRODLA.md).

## Etapy MVP 0.1 (kontrakty)

Każdy etap: test skryptem, raport w `reports/L*/` (wykres z „Jak czytać” na PNG), wpis w PROGRESS, lokalny commit.

| Etap | Co | Test zaliczenia | Stan |
|---|---|---|---|
| L0 | repo, `uv`, jar MATSim 2026.0, smoke (10 agentów) | `check_events.py --expect-car-legs 20`, 0 stuck | ✅ |
| L1 | dane: kopie z Kutna, BDOT10k 5 powiatów, SMH 2022, REST map hałasu, BDL Łódź | sha256 w `data/manifest.csv` | ✅ (GTFS w kroku PT) |
| L2 | obszar ŁOM (D2) i sieć (`CreateNetwork`) | `validate_network.py` ok: 1 silna spójność, trasy testowe, A1/A2 | ✅ (kontrola QGIS: użytkownik) |
| L3 | popyt (BREC, macierz, BDL) i atrybuty | sumy = GUS/BDL, złączenie obwodów tabela ↔ geometria | ✅ |
| L4 | pomiary na linkach: GPR 2025, SMH 2022, mapa 2018; podział dopasowanie/walidacja (D5) | mapa przypięć, każdy punkt z linkiem lub powodem odrzucenia | ✅ |
| L5 | plany 1% bez tła (praca + wyjścia), `validate_plans` | determinizm sha256, top-10 celów to realne obiekty, `endTime` | ✅ |
| L6 | run bez tła 1% → estymacja O-D (lekkie, ciężkie) z heksami w Łodzi (D6), `od_warnings` | brak flag S1–S4 albo opisane | ✅ S1 opisane (D9) |
| L7 | plany z tłem, run bazowy 1% × 50 it., walidacja (D5) | 0 stuck, `queues.py`, %RMSE/MAPE/GEH na dopasowaniu i walidacji | ✅ ([l7.md](../../reports/L7_baza/l7.md)) |

## Po MVP 0.1

| Krok | Co |
|---|---|
| **tryby, PT, aktywności** | 🔨 plan przyjęty 2026-12-12, A0 spike ✅ ([a0.md](../../reports/A0_spike/a0.md)), A2 komunikacja ✅ ([a2.md](../../reports/A2_pt/a2.md)), A3 wybór trybu ✅ ([a3.md](../../reports/A3_tryby/a3.md), ASC niekalibrowane), A1 plany dnia ✅, A1b uczniowie i wiek wg BDL ✅ ([a1.md](../../reports/A1_plany_dnia/a1.md)), A4 stałe ASC ✅ S2 ±1 pp ([a4.md](../../reports/A4_asc/a4.md)), A5 tło 🔨 macierze i plany gotowe, run do uruchomienia ([a5.md](../../reports/A5_tlo/a5.md)): [plan_tryby_pt_aktywnosci.md](plan_tryby_pt_aktywnosci.md) (A0 spike → A1 plany dnia → A2 komunikacja → A3 wybór trybu → A4 stałe ASC → A5 tło → A6 baza); dopasowania natężeń wstrzymane 2026-12-12 |
| PT | ✅ import techniczny GTFS z easy-GTFS-RT (D8), bez agentów PT ([pt_import.md](../../reports/PT_import/pt_import.md)); dalej: agenci PT i wybór trybu |
| L8 kalibracja | 🔄 runda 2 (kroki 0–3) zrobiona: N1 + tło z CV (D11, D12) poprawia walidację ponad rozrzut seedów (mapa 2018 58,0 → 49,9%, primary 1,32 → 0,97, tertiary 0,63 → 0,70); baza przełączona; runda 3: SPSA i Cadyts bez poprawy (D14), poprawiona walidacja (mapa 2018: 41,9%) [l8_runda3.md](../../reports/L8_kalibracja/l8_runda3.md); runda 4: audyt przypięcia liczników (4 z 124 poprawione), nowe tło i 25% bez poprawy ponad szum seedów, baza bez zmian, D15 do akceptacji [l8_runda4.md](../../reports/L8_kalibracja/l8_runda4.md). Pasy i klasy dróg: wariant A (wg liczby pasów) obiecujący, B i B2 (wytyczne wg klas) odrzucane, czeka na decyzję [pasy.md](../../reports/L8_kalibracja/pasy/pasy.md). Pozostałe kroki z 4–7 (popyt lokalny, freespeed, Cadyts, 25%) do zrobienia: [l8_runda2.md](../../reports/L8_kalibracja/l8_runda2.md), [l8.md](../../reports/L8_kalibracja/l8.md) |
| skala | 25% dla wyniku końcowego (L8 krok 7); na GitHub Actions (D13) |
| tło | heksy brzegowe H20/H21 (S1, D9), przekroje SMH do sprawdzenia w QGIS (PD18, PD26), PD17 2,3× bez tła |
| profil tła | SCPR z ŁOM zamiast Lisicy (D7) |
| dane | Łódzkie Badanie Ruchu 2026–2027: car share, cele, czasy |
