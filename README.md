# MATSim Łódź (MVP 0.1)

Agentowa symulacja ruchu samochodowego MATSim 2026.0 dla Łodzi i Łódzkiego Obszaru Metropolitalnego (ŁOM: Łódź + 26 gmin). Metoda jest przeniesiona z modelu [MATSim Kutno](../matsim-kutno) (baza R9.5): dojazdy do pracy, wyjścia mieszkańców i ruch tła estymowany z pomiarów natężeń. Decyzje: [docs/projekt/DECISIONS.md](docs/projekt/DECISIONS.md), stan prac: [docs/projekt/ROADMAP.md](docs/projekt/ROADMAP.md), źródła: [docs/ZRODLA.md](docs/ZRODLA.md).

## Co jest w modelu

| Element | Źródło | Uwagi |
|---|---|---|
| Sieć car ŁOM + 3 km | OSM Geofabrik łódzkie 2026-10-15 | 31,6 tys. węzłów, 71,4 tys. linków; prędkości `f_g` i zakazy skrętu jak w Kutnie (D7) |
| Mieszkańcy pracujący w Łodzi | BDL P4507 2024 − wyjeżdżający, rozkład na 3 839 obwodów BREC | domy w budynkach BDOT10k (obrys × kondygnacje) |
| Przyjeżdżający i wyjeżdżający | macierz dojazdów GUS NSP 2021 | z gmin ŁOM: dom/praca w budynkach; spoza ŁOM: wjazd na granicy, odcięcie > 100 km |
| Udział auta | 0,65 (Łódź 2021, MGR 2023), praca z domu 7,3% | D4 |
| Wyjścia mieszkańców | GUS Mobilność 2024 (łódzkie) × 0,424 | zakupy (sklepy OSM), usługi, odwiedziny, rekreacja, zdrowie, podwożenie |
| Ruch tła lekki i ciężki | estymacja O-D z GPR 2025 i SMH 2022 | strefy: wjazdy graniczne, gminy ŁOM, heksy 3 km w Łodzi (D6) |
| Walidacja | 1/3 punktów GPR i SMH, SMH 2022 tab. 3, Mapa akustyczna 2018 | D5 |

Próbka 1% (D3), 50 iteracji, tylko samochód. Wyniki walidacji: [reports/L7_baza/l7.md](reports/L7_baza/l7.md) (drogi GPR: %RMSE walidacji 37%; ulice Łodzi: model ok. 0,5–0,85 pomiaru; kongestia z próbki 1% zawyżona i nieinterpretowalna). Model nie ma transportu publicznego, roweru, pieszych ani wyboru trybu.

## Jak odtworzyć

Dane surowe nie są w gicie; każdy plik ma URL i SHA-256 w `data/manifest.csv`. Python przez `uv`, Java 25 (Temurin) w `C:\Program Files\java25`. W konsoli Windows ustaw `PYTHONIOENCODING=utf-8`.

```bash
uv sync
# 1. dane: pliki z data/manifest.csv do data/raw/; skrypty pobierania
uv run python pipeline/halas_pobierz.py         # REST map hałasu Łodzi (warstwy 33 i 26)
uv run python pipeline/bdl_lodz.py              # BDL: P4507/P4508, P4181
# 2. obszar i sieć
uv run python -W ignore pipeline/make_area.py
cd matsim && ./mvnw -B package -DskipTests && cd ..
java -Xmx10g -cp matsim/matsim-example-project-0.0.1-SNAPSHOT.jar org.matsim.lodz.CreateNetwork \
  data/raw/osm/lodzkie-261015.osm.pbf scenarios/lodz/area/network_area.wkt scenarios/lodz/area/towns.wkt \
  config/network.properties scenarios/lodz/network.xml.gz
uv run python -W ignore pipeline/validate_network.py scenarios/lodz/network.xml.gz
# 3. popyt i atrybuty
uv run python -W ignore pipeline/demand.py
uv run python -W ignore pipeline/attributes.py
# 4. pomiary na linkach
uv run python -W ignore pipeline/g5_gpr.py
PYTHONPATH=pipeline uv run python -W ignore pipeline/pomiary_lodz.py
# 5. budynki, sklepy, plany bez tła (plans.py pisze border_links.csv, border_zones.py ich używa; przy pierwszym razie plans.py dwukrotnie)
uv run python -W ignore pipeline/osm_features.py
uv run python -W ignore pipeline/osm_poi.py
uv run python -W ignore pipeline/bdot_lom.py
uv run python -W ignore pipeline/plans.py scenarios/lodz/plans_l5_1pct.xml.gz
uv run python -W ignore pipeline/border_zones.py
uv run python -W ignore pipeline/plans.py scenarios/lodz/plans_l5_1pct.xml.gz
uv run python -W ignore pipeline/validate_plans.py scenarios/lodz/plans_l5_1pct.xml.gz 0.01 reports/L5_plany
# 6. runy bez tła i estymacja O-D (50 iteracji, D9): reports/L6_tlo/README.md
# 7. plany z tłem, run bazowy 1% x 50 it. x 3 seedy, walidacja: reports/L7_baza/l7.md
# PT (import techniczny GTFS ZDiT z easy-GTFS-RT): sh pipeline/build_lodz_pt.sh, reports/PT_import/pt_import.md
```

## Licencje

Kod: GPL-3.0-or-later (`LICENSE`). Dane wyjściowe: GUS (CC BY 4.0), OSM (ODbL 1.0), GDDKiA, UMŁ (mapy hałasu, licencja nieokreślona w usłudze: przed publikacją pochodnych zapytać WOŚiR UMŁ).
