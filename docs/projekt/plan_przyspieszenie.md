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
