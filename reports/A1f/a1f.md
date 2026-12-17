# a1f: godziny powrotu praca → dom wg GBR (D26)

a1e + godzina wyjazdu praca → dom w rakingu, w 7 klasach: < 13, 13–15, 15, 16, 17, 18, ≥ 19 h. Krzywa „praca – dom” pochodzi z GBR Gdańsk 2022, Rys. 46 (PDF wektorowy). Wyciąga ją `pipeline/digitize_gbr46.py`, który sprawdza też, czy krzywa „dom – praca” zgadza się z plikiem D24 (±0,15 pp). Wynik: `config/departure_work_home_gbr2022.csv`, szczyt 16–17 h (35,8%).

Powód: w a1d powroty z pracy mają TV 0,31 wobec GBR, 5% o 12–13 h (obiad w EMP) i 19% o 18 h (GBR 8%). Szczyt popołudniowy na korytarzach wypada o 18 h, a w TomTom o 16 h.

![plany a1f](a1_walidacja.png)

**Jak czytać wykres:** opis jest w stopce PNG. Niebieskie słupki to dane (GUS, GBR, SIO), pomarańczowe to plany.

| plany | a1d | a1e | a1f |
|---|---|---|---|
| TV godzin dom → praca / dom → inne / praca → dom | 0,053 / 0,224 / 0,31 | 0,051 / 0,107 / 0,31 | 0,071 / 0,100 / 0,086 |
| mediana powrotu praca → dom [h] | 16,95 | 16,95 | 16,37 |
| ruchliwość / bez podróży | 1,960 / 22,7% | 1,960 / 22,7% | 1,960 / 22,7% |
| maks. błąd par | 1,14 pp | 1,51 pp | 1,54 pp |
| neff EMP | 373 | 340 | 289 |

- Raking zbiega, a pozostałe więzy GUS mieszczą się w ±2%.
- Spadek neff do 289 oznacza, że ok. 15% mniej osób z ankiety niesie większość wagi. To koszt dopasowania trzech rozkładów godzin naraz.
- Test 2 iteracji (zimny start, stałe C3 berlin7): rc 0, 21 utkniętych nóg, auto 28%.
- Kalibracja ASC [50024269589](https://github.com/GISBoost/matsim-lodz/actions/runs/50024269589): 8 rund, potwierdzenie na 2 seedach. Udziały mieszkańców (4711 / 1): auto 46,7 / 46,4%, pt 19,7 / 20,0%, pieszo 15,9 / 16,0%, ride 11,8 / 11,8%, rower 5,9 / 5,8%; maks. błąd wobec S2 0,71 pp. Stałe: car 1,60 (a1e 1,55), ride −3,54 (−3,63), pt 0,10 (0,14), bike −1,72 (−1,73). Pliki: `asc/`.
