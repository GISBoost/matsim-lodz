# A1c: cele podróży wg funkcji odległości dla Łodzi

Plan: [plan_a1c_cele.md](../../docs/projekt/plan_a1c_cele.md), literatura: [lit_odleglosci.md](../../docs/research/lit_odleglosci.md).

## C1: plany (2026-12-14, lokalnie)

Włącza je `day_plans=on day_dest=gravity` (`pipeline/plans.py`). Waga celu = atrakcyjność × L^b · exp(c·L), parametry Rudnicki 2014, Łódź 2000.

| linia prosta [km] | A1b (czas EMP) | A1c Łódź 2000 | A1c Kraków 2003 |
|---|---|---|---|
| podróże | 115001 | 115001 | 115001 |
| średnia | 6,0 | 3,5 | 3,6 |
| mediana | 5,6 | 2,8 | 3,1 |
| < 1 km % | 12,9 | 20,3 | 17,1 |
| > 8 km % | 29,8 | 8,6 | 7,7 |
| dom–praca | 7,5 | 4,8 | 4,9 |
| dom–szkoła SP | 5,8 | 2,2 | 3,2 |
| dom–szkoła PP | 5,4 | 2,7 | 3,4 |
| dom–szkoła UNI | 5,6 | 3,7 | 3,9 |
| dom–shop | 4,4 | 2,7 | 2,5 |
| dom–service | 5,4 | 3,1 | 3,0 |
| dom–leisure | 6,1 | 3,2 | 3,1 |
| dom–visit | 7,0 | 2,7 | 2,6 |
| dom–health | 6,4 | 3,1 | 3,0 |
| dom–escort | 4,1 | 2,6 | 2,5 |
| dom–business | 10,4 | 3,1 | 2,9 |

Plany 10%, skrypt `porownanie.py`. W kolumnie A1b szkoły mają jeszcze stare, błędne położenie.

| bramka C1 | wynik |
|---|---|
| `emp_time` odtwarza A1b | ✅ sha256 planów 1% identyczny (ze starym plikiem szkół, dziś `szkoly_lodz_old.csv`) |
| dom–praca zgodne z wartością oczekiwaną | ✅ 4,8 km wobec 4,81 km ze wzoru. Plan podawał 5,2 km, bo prototyp brał rozkład miejsc pracy z planów A1b, a nie z budynków |
| ruchliwość, odsetek bez podróży, pary celów | jak A1b (pary maks. 1,10 pp: kryterium 1 pp niespełnione już w A1b) |
| korelacja uczniów ze szkołami SIO | ✅ SP 0,98, PP 0,96 (A1b: 0,93 / 0,96) |
| test 2 iteracji | ✅ rc 0 |

**Odstępstwo od planu:** szkoły też dostały wyrównanie liczby miejsc (w planie tylko praca). Bez niego korelacja z SIO spadała do 0,84 / 0,86.

Czas podróży w samych planach (odległość / założona prędkość) ma TV 0,229 wobec 0,195 w A1b. Ten wskaźnik zakłada auto 23 km/h w linii prostej, czego symulacja nie potwierdza. Rozstrzyga czas z symulacji (C2).

## Błąd znaleziony po drodze: szkoły poza Łodzią

54 z 305 szkół (16 tys. z 92,7 tys. miejsc) stało w A1 i A1b poza miastem, nawet 33 km od domów uczniów, bo adres dopasował się do ulicy o tej samej nazwie w innej gminie. Przesunięto 53 szkoły (mediana 19,7 km); skrypt przerywa teraz pracę, gdy szkoła wypada poza miasto. **Wyniki A3, A4 i A5 liczono ze złymi położeniami** (ok. 1,4 tys. z 13 tys. przyjazdów do szkół w próbce A1b).

## C2: run 10% × 50 iteracji ze starymi stałymi trybów (2026-12-14)

Run GHA 49381690889, seed 1 (seed 4711 padł na imporcie rozkładu, ERRORS 26). Pasażer jeszcze ze stałą prędkością 30 km/h (poprawka D19 wchodzi od C3).

| bramka | A5 (stare cele, seed 1) | C2 | wymagane | wynik |
|---|---|---|---|---|
| odchyłka rozkładu czasu od GUS (TV) | 0,233 (seed 4711) | **0,115** | < 0,235 | zaliczone |
| podróże > 40 min | 32,6% (seed 4711) | 13,3% | GUS 16,9% | – |
| punkty przekroczone bez tła (ze 124) | 15 | **7** | < 15 | zaliczone |
| mediana model/pomiar, mapa 2018 | 0,97 | **0,70** | ≥ 0,85 | **niezaliczone** |

| %RMSE (mediana model/pomiar) | GPR dopas. | GPR walid. | SMH dopas. | SMH walid. | ciężkie walid. | tab. 3 | mapa 2018 |
|---|---|---|---|---|---|---|---|
| A5 | 21,7% (0,89) | 28,3% (0,90) | 49,9% (1,08) | 61,6% (0,90) | 30,4% (0,84) | 41,7% (0,66) | 45,3% (0,97) |
| C2 | 25,7% (0,88) | 32,5% (0,88) | 35,9% (0,85) | 38,5% (0,68) | 30,3% (0,84) | 55,9% (0,47) | 45,9% (0,70) |

- Czas podróży i SMH wyraźnie lepsze, na ulicach miejskich za mało aut.
- Część niedoboru to tryby: stare stałe przy krótszych podróżach dają 37,9% kierowców zamiast 46% (pieszo 27,2% zamiast 16%). Mieszkańcy robią autem 2,9 mln km na dobę. Po dojściu do 46% będzie ich więcej; czy mediana wróci do 0,85, pokaże C3.
- Tło jest jeszcze z A5, dobrane do dłuższych podróży. Nowe powstaje w C4.
- Popytu nie podkręcamy pod liczniki (plan, ryzyka).
