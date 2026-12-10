# PROGRESS

Dziennik etapów (najnowsze na dole). Kontrakty etapów: [ROADMAP.md](ROADMAP.md).

## 2026-12-10

- **L0 ✅** Repo `matsim-lodz` (git lokalnie), `uv sync` (Py 3.12, zależności jak Kutno), jar MATSim 2026.0 (Java 25, klasa sieci `org.matsim.lodz.CreateNetwork` = `CreateKutnoNetwork` + poprawka pasów 0). Smoke: `check_events.py --expect-car-legs 20` → ok, 0 stuck (ERRORS 1: ścieżka output).
- **L1 ✅** Dane: 41 plików skopiowanych z `matsim-kutno/data/raw` (sha256 zgodne z manifestem Kutna), BDOT10k 5 powiatów (197 MB), SMH 2022 Łódź (PDF), raport Mapy akustycznej 2018 (kopia od użytkownika, markitdown → [notatka](../research/mapa_akustyczna_2018.md)), REST: warstwa 33 (4 268 odcinków) i 26 (60 punktów), BDL Łódź (P4507 2024 = 284 429, P4508 = 324 210, P4181). Manifest: 53 pliki. GTFS: w kroku PT (D8).
- **L2 ✅** Obszar: ŁOM 2 431,6 km² (Łódź 292,9 km², 27 jednostek), obszar sieci 3 290 km² (bufor 3 km). Sieć: 31 602 węzły, 71 446 linków, 15 358 km (motorway 415 km: A1, A2, S8, S14 otagowane `motorway`), 726 relacji zakazu skrętu → 804 pary linków, 5 zawrotek granicznych, 2 linki z `lanes=0` poprawione. `validate_network.py`: 1 silna spójność, 90/90 tras testowych, ok. Raport: `reports/L2_siec/` (`network.json`, `network.png`, `create_network.log`). Do kontroli w QGIS (użytkownik): zasięg i wyspy.
- **L3 ✅** `demand.py`: Łódź 3 839 obwodów (suma 670 642 = wiersz 1061 tabeli BREC; „-” w 50 obwodach = 0), 2 obwody bez geometrii BREC (4931604, 4933234: dom w rejonie, ZAŁOŻENIE). Pracujący mieszkańcy pracujący w Łodzi: reg 258 125 (P4507 284 429 − wyjeżdżający 26 304), bazowy D5 299 023. Przyjeżdżający 63 622 (z gmin ŁOM 39 601; bez Jeżowa), wyjeżdżający 26 304. `attributes.py`: populacja Łodzi 670 532 osoby z atrybutami (piramida wobec BDL P4181: TV 0,14 pp). Raport: `reports/L3_popyt/` (`demand.png`, `atrybuty.json`), `scenarios/lodz/validation/f3_demand.json`.
