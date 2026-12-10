# ERRORS

Numerowana lista: co poszło źle → przyczyna → reguła. Lekcje Kutna: `../matsim-kutno/docs/projekt/ERRORS.md` (1–36), obowiązują też tutaj.

1. **Smoke zapisał output na Pulpit (`C:\Users\Michal\Desktop\output\f1_smoke`).** Config smoke z Kutna ma `outputDirectory = ../../output/f1_smoke`, a ta ścieżka jest względna do katalogu roboczego, nie configu (gotcha Kutna). Katalog usunięty. → W configach `output/...` względnie do katalogu repo; po pierwszym runie sprawdź, gdzie trafił output. (Ten sam zapis jest w smoke Kutna.)
2. **BDL zwrócił 140 z 276 zmiennych P4181 bez błędu.** Domyślny `page-size` endpointu `data/by-unit` to 10, a zapytanie miało 20 zmiennych. → Zawsze `page-size` ≥ liczba zmiennych i `assert` liczby wierszy po pobraniu. Do tego limit zapytań bez klucza (429): paczki po 20, przerwa 3 s, ponowienie z czekaniem.
3. **Założyłem, że w liście zmiennych P4181 `n1` = wiek.** Jest odwrotnie (`n1` = płeć, `n2` = wiek); wykryte przed użyciem. → Przed parsowaniem metadanych BDL wypisz kilka rekordów.
