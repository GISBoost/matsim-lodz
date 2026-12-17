# a1g: tło lekkie wyznaczane kosztem trasy jak w MATSim (D27)

a1g to a1e z nową macierzą tła lekkiego `background_od_a1g_lcv`, policzoną przez `background_od.py dcost=0.02726`. Mieszkańcy, stałe trybów i ruch ciężki (C4) są jak w a1e, więc zmienia się jedna rzecz.

## Przyczyna (diagnoza 2026-12-17)

- Estymacja a1e trafiała w liczniki autostrad: na A2 91613 dawała 22,1 tys., tyle samo co pomiar. Run dawał tam tylko 12,9 tys. Na autostradach i ekspresówkach stosunek run / estymacja wynosił ok. 0,86.
- Sprawdziłem to na próbie 4 000 agentów tła a1e, licząc przejazdy przez liczniki autostrad:

  | Sposób wyznaczania tras | Przejazdy |
  |---|---|
  | sam czas (jak estymacja) | 5 523 |
  | czas + koszt odległości (jak router MATSim; berlin7: 1 km ≈ 27 s) | 4 627 |
  | faktyczny run | 4 571 |

  Skrypt diagnostyczny: `output/a1e_run/route_cost_check.py` (tylko lokalnie).
- Zapis: ERRORS 32, D27.

## Estymacja

| | a1e | a1g |
|---|---|---|
| tło lekkie, podróży/dobę | 413,6 tys. | 379,8 tys. |
| CV %RMSE (τ, iteracje) | 43,6 (15, 3) | **39,5** (15, 2) |
| `od_warnings` | brak flag | brak flag (S1 2,79) |

**Ruchu ciężkiego z `dcost` nie przyjąłem**, bo CV %RMSE wzrosło z 36,0 do 53,4 (`../L6_tlo/k2_od_a1g_heavy.json`). Router MATSim liczy trasy ciężarowych po prędkości linku, a estymacja zakłada dla nich limit 80 km/h. To osobna niespójność, do zbadania.

## Run [50041577693](https://github.com/GISBoost/matsim-lodz/actions/runs/50041577693)

- Udziały mieszkańców (seed 4711 / 1): auto 46,7 / 46,2%, pt 19,8 / 20,1%. Mieszczą się w ±1 pp celu S2.
- Lokalny test na 2 iteracjach: rc 0, 3 utknięte nogi.

| %RMSE (FHWA) | a1e | a1g | rozrzut planów |
|---|---|---|---|
| lekkie GPR dopasowanie / walidacja | 25,3 / 30,2 | **21,4** / 31,7 | 0,3 pp |
| lekkie SMH dopasowanie / walidacja | 35,2 / 43,4 | 34,8 / 44,2 | 1,4 pp |
| ciężkie razem / SMH (walidacja) | 29,8 / 50,6 | 30,1 / 43,5 | 8,4 pp |
| mapa 2018 | 41,6 | 41,5 | |
| run / estymacja na autostradach (mediana) | 0,86 | **0,97** | |
| indeks korytarzy MAE 6–21 h | 0,22 | 0,25 | |
| udział nocy 22–6 w punktach SMH, mediana | 5,0% | 4,9% | 7,0% (pomiar) |

**Bramka D23 niezaliczona**: lekkie GPR na licznikach walidacyjnych pogorszyły się o 1,5 pp, a rozrzut planów to 0,3 pp.

- **Poprawka działa zgodnie z zamiarem.** Na autostradach run zgadza się teraz z estymacją (0,86 → 0,97), a lekkie GPR na licznikach dopasowania poprawiły się o 3,9 pp.
- **Pogorszenie na 31 licznikach walidacyjnych GPR ma dwa źródła:**
  - Odcinek S14/S14c 91827: model ma 1,4 pomiaru. Sam ten punkt odpowiada za całe 1,5 pp pogorszenia. Bez niego a1g ma 29,7%, a a1e 31,2%.
  - Drogi krajowe i wojewódzkie poza autostradami: na licznikach bez A i S błąd rośnie z 42,6 do 45,4%. Przykłady: DK72 91716 ma model/pomiar 0,5, DW488 10151 ma 0,7.
- **Wniosek:** niespójność została usunięta, ale ujawniła słabość samej estymacji. Tła lekkiego jest o 8% mniej, a odcinki obwodnicy bez licznika dostają za dużo tranzytu. Następny krok dotyczy więc estymacji (podziału tranzytu między obwodnicę a drogi krajowe), a nie routera.

## Jak czytać tabele

- %RMSE według FHWA: RMSE podzielone przez średnią z pomiarów. Mniej znaczy lepiej.
- „Dopasowanie” to liczniki, do których estymacja dopasowuje tło. „Walidacja” to niezależna 1/3 liczników (D5).
- „Run / estymacja” to mediana ilorazu natężenia z runu do natężenia założonego w estymacji (`model_plus_bg`) na odcinkach A i S.
- Wykresy walidacji: `walidacja/walidacja.png`, profil dobowy: `../przeglad/profil_a1g/`.
