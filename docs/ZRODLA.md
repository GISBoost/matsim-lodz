# Źródła danych (MATSim Łódź)

Pliki i sumy SHA-256: `data/manifest.csv`. Opis źródeł wspólnych z Kutnem (ograniczenia, metoda): `../matsim-kutno/docs/ZRODLA.md`.

| Źródło | Plik (`data/raw/`) | Co z niego wiemy | Ograniczenia | Gdzie użyte |
|---|---|---|---|---|
| GUS NSP 2021, ludność w rejonach i obwodach spisowych | `gus/ludnosc_rejony_obwody_nsp2021.xlsx` | Łódź 670 642 os., 5 delegatur; gminy ŁOM | Bez krzyżowania płci z wiekiem | `demand.py`, `attributes.py` |
| GUS NSP 2021, macierz przepływów do pracy | `gus/macierz_przeplywow_nsp2021.xlsx` | FACT_CHECK #3 | Najemni, brak przepływów < 3 os. i wewnątrz gminy, adres pracodawcy | `demand.py` |
| GUS NSP 2021, rynek pracy | `gus/rynek_pracy_nsp2021_tablice.xlsx` | Wskaźniki zatrudnienia miast łódzkiego (Kutno D5) | Tylko województwo | `demand.py`, `attributes.py` |
| BDL P4507/P4508 2024 | `g2/bdl_lodz.json` | FACT_CHECK #4 | Rejestry wg siedziby płatnika | `config/lodz.toml [demand]` |
| BDL P4181 NSP 2021 | `g_atrybuty/bdl_P4181_nsp2021_lodz.csv` | Wiek × płeć, Łódź/łódzkie/Polska | — | `attributes.py` |
| CEPiK 2019, Eurostat, GUS Mobilność 2024 | `g_atrybuty/`, `gus_transport/` | Jak w Kutnie (D30, D32, D36) | Województwo, nie Łódź | `attributes.py`, `config/lodz.toml` |
| GUS BREC 2021 (geometria) | `brec/` | Granice gmin, rejonów, obwodów | Łódź jako 5 delegatur | `make_area.py`, `plans.py` |
| OSM Geofabrik łódzkie 2026-10-15 | `osm/lodzkie-261015.osm.pbf` | Sieć, budynki, landuse, sklepy | Jakość tagów | `CreateNetwork`, `osm_features.py`, `osm_poi.py` |
| BDOT10k 2025/2026, powiaty 1061, 1006, 1008, 1020, 1021 | `bdot10k/*_GPKG.zip` | Budynki z funkcją i kondygnacjami | Daty aktualizacji różne per powiat | domy (D28 Kutna), cele wyjść |
| GDDKiA GPR 2025 (DK, DW) | `g5/gpr2025/` | 97 punktów w ramce ŁOM | Jedna wartość na odcinek, doba | kalibracja i walidacja (D5) |
| GDDKiA SCPR 2025 | `g5/scpr2025/` | Karty stacji (Lisica, 10617, 10636) | Krzywe tylko jako wykres | profil tła (D7) |
| Mapa akustyczna Łodzi 2018 (raport + REST warstwa 33) | `halas/mapa_akustyczna_2018.pdf`, `halas/akustyczna2018_drogi.json` | 4 268 odcinków, lekkie/ciężkie × 3 pory; [notatka](research/mapa_akustyczna_2018.md) | Jednostki niepodane, wartości przypisane do ciągów, stan 2018 | walidacja (D5) |
| SMH 2022 Łódź, część opisowa + REST warstwa 26 | `halas/smh2022_lodz_czesc_opisowa.pdf`, `halas/smh2022_punkty_drogi.json` | Tab. 3 (79 ulic, SDR), tab. 18 (30 punktów, kategorie, dzień/noc) | Pomiar 24 h w maju–czerwcu 2022 | kalibracja (tab. 18) i walidacja (tab. 3), D5 |
| Raport „Mapy hałasu jako źródło natężeń ruchu” (użytkownik, 2026-12-08) | `halas/mapy_halasu_natezenia_ruchu_md.zip` | Przegląd źródeł; liczby sprawdzane u źródła | Raport pomocniczy, nie źródło liczb | plan D5 |
| SUMP ŁOM 2024, MGR 2023 (Łódź 2021) | `badania_ruchu/sump_lodzkie/` | Skład ŁOM, udział kierowcy 65,18% | Ankiety, okres COVID | D2, D4 |
| GTFS ZDiT Łódź 2026-12-08 (archiwum easy-GTFS-RT, D8) | `gtfs/lodz_static_gtfs_2026-12-08.zip` | 129 linii, 10 235 kursów w dniu, 3 przystanki z (0, 0) | Licencja źródła (otwarte.miasto.lodz.pl) do potwierdzenia | `scenarios/lodz_pt/` (import techniczny) |
| Literatura: próbka, przepustowość, Cadyts (przegląd agenta, 2026-12-10) | [research/lit_kalibracja_matsim.md](research/lit_kalibracja_matsim.md) | Próbka ≥ 10% (Ben-Dor i in. 2021: 20–25%); przepustowość wlotu z sygnalizacją s·g/C 760–855 (FHWA/HCM 2000), mediana SUMO 1164 (Rakow i in. 2021), Berlin ≥ 845; Supersonic: primary 1500, secondary 800, tertiary 600; Cadyts `cadyts-integration:2026.0` (repo.matsim.org) | Część pełnych tekstów za paywallem (statusy w pliku) | D10, D11 (L8) |
| Literatura: estymacja O-D z liczników (przegląd agenta, 2026-12-10) | [research/lit_odme.md](research/lit_odme.md) | Wiarygodność zależy od r = pary/liczniki (Marzano i in. 2009; Łódź r ≈ 124); wczesne zatrzymanie ≈ regularyzacja ridge (Yao i in. 2007); TAG M3.1: walidacja na niezależnym zbiorze; FHWA 2010 %RMSE wg klas | Spiess 1990 tylko z drugiej ręki; mapa 2018 bez literatury o wagach pseudo-pomiarów | D12 (L8) |
| He i in. 2020, MATSim-NYC (arXiv 2008.04762) | tylko odczyt online | SPSA na 12 współczynnikach przepustowości, 19 miejsc pomiaru, błąd screenlines < 5% | Prędkości z INRIX, u nas brak odpowiednika | M1, M2 (L8 runda 3) |
| Wei i in. 2025, kalibracja przepustowości linków (PLS) | tylko odczyt online | Sztokholm, prawda syntetyczna, MAPE 0,045 → 0,034; linki za wąskim gardłem nieidentyfikowalne | Stałe trasy, brak danych rzeczywistych | uzasadnienie małej liczby parametrów w M2 |
