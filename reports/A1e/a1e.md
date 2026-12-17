# a1e: godziny wyjść dom → inne cele wg GBR (D25)

Rozszerzenie D24 o godziny wyjazdu dom → cele inne niż praca i szkoła (5 klas: < 8, 8–11, 11–13, 13–16, ≥ 16 h). Powód: dziura 11–13 h w planach z EMP i puste korytarze w południe ([przegląd](../przeglad/przeglad_2026-12-15.md#popyt-w-ciągu-dnia-i-sygnalizacja-2026-12-16)). Tło jak w planach a1d przed kalibracją (lekkie C4, ciężkie C4b).

![plany a1e](a1_walidacja.png)

**Jak czytać wykres:** opis jest w stopce PNG. Niebieskie słupki to dane (GUS, GBR, SIO), pomarańczowe to plany.

| plany | a1d | a1e |
|---|---|---|
| TV godzin dom → praca / dom → inne | 0,053 / 0,224 | 0,051 / 0,107 |
| mediana wyjazdu dom → inne [h] | 11,55 | 10,38 |
| ruchliwość / bez podróży | 1,960 / 22,7% | 1,960 / 22,7% |
| maks. błąd par (dom → szkoła) | 1,14 pp | 1,51 pp |
| raking: neff / maks. błąd / zbieżność | 373 / 2,0% / tak | 340 / 2,0% / tak |

Test lokalny 2 iteracji (zimny start, stałe C3 berlin7): rc 0, 20 utkniętych nóg (a1d: 32), auto 28% (oczekiwane przy zimnym starcie, ERRORS 29).

## Stałe trybów (run 49901232356, 2026-12-17)

8 rund, stałe po rundzie 8: car 1,548, ride −3,627, pt 0,139, bike −1,727 (`asc/`). Przebiegi potwierdzające: auto 46,6 / 46,2%, pt 19,9 / 20,1%, walk 15,7 / 15,9%, ride 11,8 / 12,0%, bike 5,9 / 5,8%, wszystko w ±1 pp S2.

## Tło i run

- Lekkie `a1e_lcv`: 413,6 tys. podróży/dobę, τ = 15, 3 iteracje.
- `od_warnings`: brak flag (S1 4,13).
- Plany `plans_a1e_bg_10pct`. Test 2 iteracji: rc 0, 3 utknięte nogi, auto 42% (ciepły start).
- Run `a5.yml`: w toku (numer w PROGRESS).
