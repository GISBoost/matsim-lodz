# Plan: przyspieszenie symulacji i cel jakości (D30)

Cel: 100× przepustowości eksperymentów przy tej samej jakości; %RMSE < 15% i GEH < 5 (≥ 85% punktów) na licznikach dopasowania GPR. Walidacja niezależna, raportowana obok.

Stan wyjściowy (2026-12-18): MATSim 2026.0, PT symulowane w QSim, 10% próbki, 50 iteracji, run a5 ok. 57–61 min na runnerze GHA (2 seedy równolegle), kalibracja ASC ok. 7 h. Lekkie GPR dopasowanie 21,0%, walidacja 31,5%, GEH < 5 na 60% liczników dopasowania (a1j).

| Etap | Co | Weryfikacja | Stan |
|---|---|---|---|
| 0 | Profil iteracji: mobsim, routing, replanning, scoring, zapis (stopwatch, lokalnie 5 it.) | tabela czasów, wersje, seed | zrobione |
| 1 | Siatka `qsim.numberOfThreads` / `global.numberOfThreads`; eventy i plany tylko w ostatniej iteracji | metryki jak baseline w rozrzucie seedów | zrobione: brak zysku, zostaje 8/8 |
| 2 | PSim (`org.matsim.contrib:pseudosimulation:2026.0`, osobny commit), `iterationsPerCycle` 5/10/15/25 × replanning rate, PT `fullTransitPerformance` i `waitAndStopStopTimes` | tylko iteracje QSim: ukończone podróże, zatory, walidacja wobec a1j | |
| 3 | Eksploracja 1% + PSim, potwierdzenie 10% QSim na kilku seedach | bramka D23 | |
| 4 | Kroki modelu (lekkie na północy, rozkład tranzytu) bez strojenia liczników walidacyjnych | %RMSE i GEH dopasowanie / walidacja osobno | |

Raportować osobno: przyspieszenie iteracji QSim, całego runu, pełnej kalibracji do tego samego błędu; jakość na walidacji; zatory, nieukończone podróże, pamięć, CPU.

Źródło: zadanie użytkownika (plik `CLAUDE_TASK_MATSIM_100X_SPEEDUP.md`, poza repo), README PSim: https://github.com/matsim-org/matsim-libs/tree/main/contribs/pseudosimulation

## Ustalenia (2026-12-18)

- Profil lokalny (a1j, 2 it., 12 wątków): iteracja 37–49 s, mobsim 25–39 s (65–80%), replanning ≤ 6 s, scoring i zapis ≤ 6 s. Na GHA (4 vCPU) 50 it. ≈ 59 min, czyli ok. 70 s na iterację.
- Config ma `global.numberOfThreads = 8` i `qsim.numberOfThreads = 8` przy 4 vCPU runnera GHA: możliwy oversubscription. Siatka wątków: runy w `output/d30_bench_runs.txt`.
- **PSim 2026.0 nie ma `psim.transitEmulation`** (jest tylko `iterationsPerCycle` i `fullTransitPerformanceTransmission`). `RunPSim` w 2026.0 ma zakomentowane wiązanie rejestratora wydajności PT, a `PSim` wymaga wstrzykniętego `TransitEmulator`. README z gałęzi `main` opisuje nowsze API (linia 2027.0). PT w Łodzi jest symulowane w QSim, więc PSim na 2026.0 wymaga własnego kodu w Javie: przełącznik mobsim w `MatsimModelImplementation` + powiązanie `TransitEmulator` (np. `TransitPerformanceFromPSimSpecificImplementation`) + rejestrator wydajności PT. Alternatywa: przejście na MATSim 2027.0 (zmiana wersji całego projektu).

## Etap 1: siatka wątków na GHA (2026-12-18)

Tryb `bench` (10 it., seed 4711, plany a1j, ciepły start), runy w `output/d30_bench_ids.txt`. Średnia z iteracji 1–10 (`stopwatch.csv`):

| qsim / global | krok „Run” [min] | iteracja [s] | mobsim [s] | auto it. 10 |
|---|---|---|---|---|
| **8 / 8 (obecnie)** | **13,7** | **47,6** | **34,5** | 57,53% |
| 4 / 8 | 15,3 | 52,6 | 38,6 | 57,53% |
| 4 / 4 | 14,5 | 53,9 | 40,9 | 57,52% |
| 2 / 4 | 17,3 | 56,9 | 41,8 | 57,52% |
| 1 / 4 | 15,0 | 56,9 | 45,6 | 57,51% |

- Obecne 8 / 8 jest najszybsze mimo 4 vCPU. Różnice ≤ 20%, więc wątki nie dają przyspieszenia.
- Wynik zależy od `global.numberOfThreads` (8 i 4 dają inne udziały w 4. miejscu po przecinku) i od 1 wątku QSim. Zmiana wątków zmienia losowość, nie jakość.
- Mobsim to 72% iteracji. Narzut poza iteracjami (start, analiza SimWrapper na końcu) ok. 5 min na run.
- Wniosek: przyspieszenie musi przyjść z mobsim (PSim), mniejszej próbki w eksploracji i równoległych jobów GHA, nie z konfiguracji wątków.

## Stan 2026-12-18 (wstrzymane na prośbę użytkownika)

- **Próbka 1%** (`pipeline/subsample_plans.py`, runy 50375885094, 50375960876): run 11–18 min zamiast ok. 60 min, ale lekkie GPR dopasowanie 25,8% (10%: 21,0%), ciężkie GPR walidacja 24 / 33% między podpróbkami (10%: 18,4%). Tylko do zgrubnego przesiewu. Wyniki: `reports/D30/walidacja_1pct_s{1,2}/`.
- **PSim** (`PSimSetup.java`, `ScheduleTransitEmulator.java`, commit 6b805bb): bez modułu `psim` run bajt w bajt jak wcześniej. Test lokalny 10%, 6 it., cykl 3: iteracja PSim 3–18 s, QSim 46–51 s; te same osoby PSim / QSim: auto 0,98 (mediana), PT 1,04. Na 1% auto tylko 0,75 (puste przedziały czasu). Poprawka wobec kontrybucji 2026.0: jej kalkulator czasów zerował się w iteracjach PSim (auto 0,52). Siatka na GHA (cykle 5, 10, 25; `output/d30_psim_runs.txt`) policzona, **walidacja nieskończona** (przerwana).
- **Plany i walidacja**, wynik identyczny (sha256 planów a1j 787e6ab7…, `walidacja.json` bez zmian): `plans.py` 6 min → 1 min 55 s (bez `attrs` w pandas, cache `dissolve`, Dijkstra w procesach `sp_pool.py`, zapis XML z numpy, cache domów na obwód; `day_plans.py`, `errands.py` bez pandas w pętlach). Walidacja 70 s → 27 s (pierwszy raz) / 2 s (cache `link_volumes_d30.csv` przy eventach). Cel 10× dla planów nieosiągnięty (ok. 3×). Następne: etap „plany dnia” 40 s, „tło” 23 s, „osoby” 18 s.
- Próbka 3%: nie zaczęta.
