# FACT_CHECK — zweryfikowane fakty (data, dowód)

| # | Data | Twierdzenie | Wynik | Dowód |
|---|---|---|---|---|
| 1 | 2026-12-10 | „GTFS Łódź: KPD dane.gov.pl, dataset 1803” (`../matsim-kutno/docs/research/MATSim_Lodz_research_v2.md`) | **Fałsz.** Dataset 1803 to „Otwarte dane ZTM w Gdańsku” | `api.dane.gov.pl/1.4/datasets/1803`; źródło GTFS Łodzi: D8 |
| 2 | 2026-12-10 | Ludność Łodzi NSP 2021 | 670 642 (tabela BREC: wiersz 1061 = suma 5 delegatur; BDL P4181 ogółem) | `gus/ludnosc_rejony_obwody_nsp2021.xlsx`, `g_atrybuty/bdl_P4181_nsp2021_lodz.csv` |
| 3 | 2026-12-10 | Dojazdy do pracy, Łódź (1061011), macierz NSP 2021 | przyjeżdżający 63 622 z 891 gmin (powiaty ŁOM: zgierski 17 199, pabianicki 10 402, łódzki wsch. 10 038, brzeziński 2 074); wyjeżdżający 26 304 do 352 gmin | `gus/macierz_przeplywow_nsp2021.xlsx` |
| 4 | 2026-12-10 | Pracujący Łódź, BDL 2024 | P4507 (wg miejsca zamieszkania) 284 429; P4508 (wg siedziby) 324 210 | `g2/bdl_lodz.json` |
| 5 | 2026-12-10 | Skład ŁOM | Łódź + 26 gmin: 4 powiaty (1006, 1008, 1020, 1021) bez gm. Jeżów | SUMP ŁOM 2024, s. 20 (`badania_ruchu/sump_lodzkie/sump_lom_2024.pdf`) |
| 6 | 2026-12-10 | Kierowca w podróżach Łodzi 2021 | 65,18% (dzień roboczy), 54,61% (niedziela); praca: 82,5% transportu indywidualnego samochodem | Winiewski i in., MGR 31(1) 2023, tab. 3 i tekst s. 22 |
| 7 | 2026-12-10 | Jednostki `LD…CN` w danych Mapy akustycznej 2018 | Nie podane w raporcie (rozdz. 2.2.1); prędkości `V…` to limity, nie pomiar | `halas/mapa_akustyczna_2018.pdf`, s. 24–26 |
