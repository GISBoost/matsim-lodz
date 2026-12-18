# a1j: ciężkie z wariantem `marg=split` (D29)

a1j = a1g + macierz ciężkich `background_od_a1i_heavy_split` (D29: IPF marginesów stref granicznych na priorze, NNLS tylko dla grup wewnętrznych). Jedna zmienna wobec a1g. Tło lekkie bez zmian (`background_od_a1g_lcv`).

## Run [50074888812](https://github.com/GISBoost/matsim-lodz/actions/runs/50074888812)

Plany: 20 538 osób (10%), tło lekkie 37 979, ciężkie 5 940, `od_warnings` bez flag. Test lokalny 2 it.: rc 0, udział auta 60,6% (a1g 60,7%), 3 utknięte nogi pt (jak a1g).

| %RMSE (FHWA) | a1g | a1j | rozrzut planów |
|---|---|---|---|
| lekkie GPR dopasowanie / walidacja | 21,4 / 31,7 | 21,0 / 31,5 | 0,3 pp |
| lekkie SMH dopasowanie / walidacja | 34,8 / 44,2 | 34,9 / 44,9 | 1,4 pp |
| ciężkie GPR dopasowanie / walidacja | 18,8 / 27,5 | 20,5 / **18,4** | 8,4 pp |
| ciężkie SMH dopasowanie / walidacja | 62,3 / 43,5 | 57,5 / 45,4 | 8,4 pp |
| ciężkie razem walidacja | 30,1 | **20,7** | |
| mapa 2018 (lekkie, 2 910 odcinków) | 41,5 | 41,6 | |

Ciężkie model / mapa 2018 wg sektorów (suma po odcinkach z pomiarem ciężkich, środek 533000/433000, C = do 2 km):

| | razem | C | N | E | S | W |
|---|---|---|---|---|---|---|
| a1g | 0,70 | 0,71 | 0,41 | 0,95 | 0,73 | 0,65 |
| a1j | 0,70 | 0,70 | 0,37 | 1,04 | 0,65 | 0,66 |

**Bramka D23 zaliczona na ciężkich GPR (walidacja −9,1 pp, rozrzut planów 8,4 pp).** Reszta w rozrzucie: lekkie ±0,7 pp, ciężkie SMH +1,9 pp walidacja, −4,8 pp dopasowanie.

- Relacje kordon → cel (dotąd 0) poprawiają ciężkie na drogach zamiejskich GPR. Estymacja przewidywała −6 pp, run daje −9 pp.
- Ruchu ciężkiego na ulicach miasta to nie zmienia: model / mapa 2018 zostaje 0,70, północ spada 0,41 → 0,37. Deficyt w mieście nie bierze się z braku relacji kordon → cel.
- Ciężkie SMH (20 + 10 punktów w mieście) bez poprawy ponad rozrzut.

## Mapy

`mapy/mapa_lodz_{lekkie,ciezkie}.png`, `mapy/mapa_centrum_{lekkie,ciezkie}.png`, skrypt `reports/A1h/mapa_pomiary.py` (run seed 4711).

### Jak czytać wykres

Lewy panel: natężenie modelu (poj./dobę, oba kierunki; kolor i grubość, skala log). Środkowy: pomiary w tej samej skali (kółko GPR 2025, kwadrat SMH 2022, kropka mapa akustyczna 2018). Prawy: model / pomiar (czerwony = model za dużo, niebieski = za mało, biały = zgodnie); biała obwódka = punkt dopasowania estymacji tła, zielona = walidacja. Szara gruba linia = granica Łodzi. Porównanie z a1g: `reports/A1h/mapy/`. Na ciężkich różnica a1g → a1j jest widoczna tylko na drogach wlotowych (NE, N), ulice miasta bez zmian.

Źródła liczb: `reports/A1j/walidacja/walidacja.json`, `mapa2018_model.csv`.

## Rozrzut seedów planów nowej bazy (runy 50153000579, 50153032476, 50153066402)

Trzy zestawy planów (seed, `day_seed`, `errand_seed` = 4711, 1, 2; p4711 = plany a1j bajt w bajt), zimny start, stałe a1e, 2 seedy MATSim. %RMSE:

| | p4711 | p1 | p2 | rozrzut |
|---|---|---|---|---|
| lekkie GPR dopasowanie / walidacja | 21,3 / 31,7 | 21,1 / 31,6 | 21,4 / 32,1 | 0,3 / 0,5 pp |
| lekkie SMH dopasowanie / walidacja | 35,0 / 39,5 | 35,1 / 38,2 | 35,3 / 37,7 | 0,3 / 1,8 pp |
| ciężkie GPR dopasowanie / walidacja | 20,4 / 18,5 | 20,8 / 19,2 | 20,5 / 19,6 | 0,4 / 1,1 pp |
| ciężkie SMH dopasowanie / walidacja | 58,2 / 46,7 | 56,4 / 45,5 | 56,1 / 46,9 | 2,1 / 1,4 pp |
| mapa 2018 | 44,3 | 44,1 | 44,3 | 0,2 pp |

- Rozrzut ciężkich SMH na nowej bazie to 1,4 pp (stara baza C4: 8,4 pp). Od teraz bramka D23 używa tych wartości.
- Zimny start: lekkie SMH walidacja 38–40% wobec 44,9% w a1j (ciepły start), mapa 44% wobec 41,6%. Zimny i ciepły start nie są porównywalne wprost (ERRORS 29).
