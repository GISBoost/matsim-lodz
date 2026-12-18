# Plan: przyspieszenie symulacji i cel jakości (D30)

Cel: 100× przepustowości eksperymentów przy tej samej jakości; %RMSE < 15% i GEH < 5 (≥ 85% punktów) na licznikach dopasowania GPR. Walidacja niezależna, raportowana obok.

Stan wyjściowy (2026-12-18): MATSim 2026.0, PT symulowane w QSim, 10% próbki, 50 iteracji, run a5 ok. 57–61 min na runnerze GHA (2 seedy równolegle), kalibracja ASC ok. 7 h. Lekkie GPR dopasowanie 21,0%, walidacja 31,5%, GEH < 5 na 60% liczników dopasowania (a1j).

| Etap | Co | Weryfikacja | Stan |
|---|---|---|---|
| 0 | Profil iteracji: mobsim, routing, replanning, scoring, zapis (stopwatch, lokalnie 5 it.) | tabela czasów, wersje, seed | w toku |
| 1 | Siatka `qsim.numberOfThreads` / `global.numberOfThreads`; eventy i plany tylko w ostatniej iteracji | metryki jak baseline w rozrzucie seedów | |
| 2 | PSim (`org.matsim.contrib:pseudosimulation:2026.0`, osobny commit), `iterationsPerCycle` 5/10/15/25 × replanning rate, PT `fullTransitPerformance` i `waitAndStopStopTimes` | tylko iteracje QSim: ukończone podróże, zatory, walidacja wobec a1j | |
| 3 | Eksploracja 1% + PSim, potwierdzenie 10% QSim na kilku seedach | bramka D23 | |
| 4 | Kroki modelu (lekkie na północy, rozkład tranzytu) bez strojenia liczników walidacyjnych | %RMSE i GEH dopasowanie / walidacja osobno | |

Raportować osobno: przyspieszenie iteracji QSim, całego runu, pełnej kalibracji do tego samego błędu; jakość na walidacji; zatory, nieukończone podróże, pamięć, CPU.

Źródło: zadanie użytkownika (plik `CLAUDE_TASK_MATSIM_100X_SPEEDUP.md`, poza repo), README PSim: https://github.com/matsim-org/matsim-libs/tree/main/contribs/pseudosimulation

## Ustalenia (2026-12-18)

- Profil lokalny (a1j, 2 it., 12 wątków): iteracja 37–49 s, mobsim 25–39 s (65–80%), replanning ≤ 6 s, scoring i zapis ≤ 6 s. Na GHA (4 vCPU) 50 it. ≈ 59 min, czyli ok. 70 s na iterację.
- Config ma `global.numberOfThreads = 8` i `qsim.numberOfThreads = 8` przy 4 vCPU runnera GHA: możliwy oversubscription. Siatka wątków: runy w `output/d30_bench_runs.txt`.
- **PSim 2026.0 nie ma `psim.transitEmulation`** (jest tylko `iterationsPerCycle` i `fullTransitPerformanceTransmission`). `RunPSim` w 2026.0 ma zakomentowane wiązanie rejestratora wydajności PT, a `PSim` wymaga wstrzykniętego `TransitEmulator`. README z gałęzi `main` opisuje nowsze API (linia 2027.0). PT w Łodzi jest symulowane w QSim, więc PSim na 2026.0 wymaga własnego kodu w Javie: przełącznik mobsim w `MatsimModelImplementation` + powiązanie `TransitEmulator` (np. `TransitPerformanceFromPSimSpecificImplementation`) + rejestrator wydajności PT. Alternatywa: przejście na MATSim 2027.0 (zmiana wersji całego projektu).
