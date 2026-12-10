# PT: import techniczny GTFS ZDiT do MATSim (`scenarios/lodz_pt/`, D8)

Zakres jak w Kutnie (`../matsim-kutno/reports/etap3/g_pt_import/pt_import.md`): tylko wejścia PT (rozkład, pojazdy, sieć z linkami PT), bez agentów PT i bez wyboru trybu. Popyt i configi bazy bez zmian.

## Odtworzenie

```bash
sh pipeline/build_lodz_pt.sh                          # GTFS -> scenarios/lodz_pt/*.xml.gz (pliki poza gitem)
uv run python reports/PT_import/test_pt_lodz.py        # testy semantyczne + mapa_linii.png
java -jar <jar> run --config scenarios/lodz_pt/mini/config.xml   # 2 agentów pt, 2 iteracje
```

## Dane i decyzje

- **Feed:** `lodz_static_gtfs_2026-12-08.zip` z release'u `lodz-realized-2026-12` repo easy-GTFS-RT (D8; adres z `gtfs-dashboard/manifest.json`). Wydawca R&G PLUS dla ZDiT, ważny 2026-11-29 – 2027-12-31. Licencja źródła (otwarte.miasto.lodz.pl) niesprawdzona: do potwierdzenia przez użytkownika, jak w Kutnie.
- **Dzień: wtorek 2026-12-08** (dzień archiwum feedu). `calendar.txt` ma same zera, dni robi `calendar_dates.txt`: serwis `11567_11`, 10 235 kursów.
- **3 przystanki z (0, 0) usunięte** przed konwersją (`pipeline/pt_fix_gtfs.py`: 3878, 3879, 3880, Kalinowskiego). Kursy omijają je (jadą do następnego przystanku), współrzędnych nie zgadujemy. Bez poprawki pseudo-sieć miała linki do (-1,65 mln, -5,3 mln).
- **Pseudo-sieć `singleLinkBetweenStops`** jak w Kutnie: autobusy i tramwaje jadą po linkach `pt_*`, nie po jezdni, więc nie stoją w korkach i nie obciążają sieci car. Bez kolei (ŁKA, PKP): feed Kuranowskiego z Kutna był ważny do 2026-11-16.

## Wynik testów (`wyniki_testow.txt`)

| | wartość |
|---|---|
| linie ZDiT = GTFS | 129 = 129 |
| kursy (odjazdy) = GTFS = pojazdy | 10 235 |
| trasy (transitRoute) | 1 426 (autobus 1 127, tramwaj 299) |
| przystanki (stopFacility) | 3 434, w tym 64 bez kursów w tym dniu (bez linku) |
| linki PT | 3 370; sieć `network_pt.xml.gz` = 74 816 linków |
| trasy spójne, przystanki na trasie w kolejności, offsety niemalejące | ok |

Ostrzeżenie walidatora MATSim: odcinki o zerowej długości między przystankami w tym samym miejscu (np. pl. Niepodległości, „Infinity m/s”), artefakt pseudo-sieci.

**Mini run** (`scenarios/lodz_pt/mini/`, 2 agentów pt, 2 iteracje): p1 plac Wolności → Łódź Kaliska (tramwaj 6, autobus 10B), p2 Retkinia → Widzew (autobusy 99 i 75A), powroty 64B i 86; 8 wejść do pojazdów PT. Jeden `stuckAndAbort` kierowcy PT (72A) o 30:00 = `qsim.endTime` mini configu, nie agenta.

![mapa linii](mapa_linii.png)
