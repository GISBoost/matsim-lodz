# Otwarte modele MATSim: jak powstaje popyt i jak się je kalibruje (2026-12-14)

Punkt wyjścia: [lista otwartych modeli MATSim](https://matsim.org/install/open-data-models/) i 38 repozytoriów [matsim-scenarios](https://github.com/matsim-scenarios).
Czytane: kod (Île-de-France, Aleksandria, Berlin), skrypty kalibracji (Berlin, Drezno, Kioto), kroki budowy (Berlin, Kioto, Meksyk), opisy README pozostałych dużych miast.
**Nieprzeczytane:** pełny artykuł o Aleksandrii (J. Urban Technology 2025) i główny artykuł o Paryżu (TR-C 2021), serwisy blokują pobieranie. Wnioski o tych modelach pochodzą z kodu, README i artykułów hEART 2020 oraz Data in Brief.

## 1. Porównanie kroków

| krok | Île-de-France (eqasim) | Berlin 6.4 | Aleksandria | Łódź |
|---|---|---|---|---|
| ludność | próbka spisu z gospodarstwami | tablice wg rejonów | brak (1 osoba = 1 przejazd) | NSP/BDL, bez gospodarstw |
| plan dnia | ankieta, dopasowanie po wieku, płci, aucie, zawodzie | ankieta SrV/MiD | jedna podróż rano, godzina losowa 7–10 | EMP 2019 przeważone do GUS |
| praca | macierz dojazdów gmina–gmina, w gminie wg **odległości z ankiety** | macierz dojazdów + odległość z ankiety | losowo: 50% podróży z danych Facebooka | funkcja odległości (D17), wcześniej czas × założona prędkość |
| inne cele | odległość losowana z ankiety **dla trybu i czasu podróży**, potem najbliższy pasujący obiekt | odległość z ankiety, obiekt wg atrakcyjności | losowo wg udziałów z ankiety | funkcja odległości (D17) |
| pasażer auta | nie sprawdzałem | trasa po sieci, czas jak auto w korku | brak | **stałe 30 km/h, bez korków** |
| tryby | model wyboru z parametrami | stałe trybów do ankiety | losowo 43% auto / 57% komunikacja | stałe trybów do S2 |
| liczniki | w kodzie brak dopasowania do liczników; przepustowość × 0,9 i dodatkowo × 0,8 w Paryżu | kilka wariantów planu na osobę, wybór pasujących do liczników, dopiero potem stałe trybów | brak w kodzie | ruch tła do liczników |
| iteracje | – | 500 | 3 w opublikowanym configu | 50 |

## 2. Co z tego wynika dla Łodzi

### Pasażer auta nie stoi w korkach (błąd wcześniejszego kroku, A0/A3)

W symulacji A5 (od drzwi do drzwi, mieszkańcy):

| tryb | km/h po drodze | średnia długość |
|---|---|---|
| kierowca | 16,4 (o 8:00: 11,4) | 9,9 km |
| **pasażer** | **30,0 o każdej porze** | 10,5 km |
| komunikacja | 12,2 | 9,5 km |

W EMP kierowca i pasażer jadą prawie tak samo (28,6 i 27,5 km/h). U nas pasażer jest w szczycie ok. 2,6 razy szybszy, więc długie podróże uciekają w ten tryb: powyżej 20 km to 29% podróży wobec 12% ogółem. Dlatego stała dla pasażera wyszła skrajna (−4,8; Berlin −1,2). Berlin prowadzi pasażera po sieci z czasem auta (`networkModes = car,truck,freight,ride`).

**Poprawka:** tryb `ride` po sieci z czasem przejazdu auta. Wymaga małej zmiany w Javie i w sieci, testu 2 iteracji i nowej kalibracji stałych, więc powinna wejść **przed C3**.

### Odległości z EMP potwierdzają D17

Plik EMP, który mamy od A1, ma kolumnę z odległością podróży (`MDISTTOT_fin`). W A1 jej nie użyłem: liczyłem odległość z czasu i założonej prędkości. To główna przyczyna za długich podróży.

| cel (dom-X, km po drodze) | EMP n | EMP mediana | EMP średnia | A1b mediana | A1b średnia | A1c mediana | A1c średnia |
|---|---|---|---|---|---|---|---|
| wszystkie | 7063 | 3.0 | 6.7 | 7.5 | 8.1 | 3.8 | 4.8 |
| work | 1162 | 7.1 | 12.4 | 10.3 | 10.1 | 5.6 | 6.5 |
| school | 506 | 2.0 | 3.4 | 6.1 | 7.6 | 2.5 | 3.5 |
| shop | 1398 | 2.0 | 3.9 | 5.8 | 6.1 | 3.0 | 3.9 |
| service | 163 | 2.0 | 4.6 | 7.6 | 7.3 | 3.8 | 4.4 |
| visit | 654 | 4.0 | 7.6 | 8.7 | 9.1 | 3.1 | 4.0 |
| leisure | 566 | 3.5 | 7.2 | 7.3 | 8.3 | 3.8 | 4.4 |
| escort | 941 | 1.7 | 3.2 | 4.7 | 5.6 | 2.9 | 3.9 |
| health | 332 | 4.0 | 6.7 | 8.5 | 8.6 | 3.5 | 4.2 |
| business | 81 | 8.0 | 16.2 | 13.4 | 13.0 | 3.9 | 5.0 |
| nhb | 1239 | 4.0 | 6.9 | 6.7 | 7.3 | 3.7 | 4.6 |

| klasa km | EMP % | A1b % | A1c % |
|---|---|---|---|
| 0-1 | 26.2 | 8.1 | 13.7 |
| 1-2 | 15.6 | 8.4 | 14.1 |
| 2-5 | 24.5 | 15.1 | 32.4 |
| 5-10 | 18.1 | 33.1 | 27.9 |
| 10-20 | 9.4 | 31.7 | 10.6 |
| 20-1e+09 | 6.2 | 2.5 | 0.2 |

| tryb | EMP udział % | EMP mediana km | EMP średnia km | EMP prędkość km/h (suma km / suma czasu) | mediana min |
|---|---|---|---|---|---|
| bike | 4.9 | 3.0 | 4.7 | 14.7 | 15 |
| car | 47.1 | 5.0 | 9.3 | 28.6 | 15 |
| pt | 10.7 | 4.0 | 7.8 | 13.3 | 30 |
| ride | 10.9 | 5.0 | 9.0 | 27.5 | 15 |
| walk | 26.4 | 0.8 | 1.1 | 4.2 | 10 |

Km po drodze; plany Łodzi = linia prosta × 1,35. EMP: francuskie miasta 200 tys.–2 mln, dni robocze, wagi ankiety. Skrypt: `emp_odleglosci.py`.

- D17 sprowadza medianę z 7,5 do 3,8 km (EMP: 3,0). Danych EMP nie użyto do doboru funkcji, więc to niezależne potwierdzenie.
- Nadal za mało podróży do 1 km (14% wobec 26%) i powyżej 20 km (0,2% wobec 6%; plany obejmują tylko cele w Łodzi).
- Francja to nie Łódź, dlatego nie dostrajam funkcji do EMP.

### Korki

Auto w pojeździe jedzie średnio 17 km/h, w szczycie 12–13 km/h, przy 41 km/h bez ruchu. Za długie podróże dokładają ruchu, więc C2 powinno to poprawić. Przepustowości z Paryża (× 0,8) nie przenoszę: pogłębiłaby korki, a nie mamy dla niej źródła.

### Cel udziałów trybów zależny od odległości

Drezno ma w skrypcie przeliczenie docelowych udziałów na rozkład odległości w modelu (`calc_adjusted_mode_share`). U nas S2 to jeden udział dla wszystkich odległości. Można to zrobić dopiero z Łódzkim Badaniem Ruchu.

### Kilka planów na osobę i wybór wg liczników

Robią to Berlin i Meksyk. To dopasowanie celów mieszkańców do liczników, więc potrzebna byłaby osobna decyzja: dziś dopasowujemy tylko tło.

### Dane Facebooka (Aleksandria)

- Wejście: liczba przemieszczeń między kaflami mapy. Kod mnoży ją przez 2,08, losuje punkty w kaflach, godzinę 7–10, tryb i cel. Nie ma powrotów ani łańcuchów.
- Model jest prostszy od naszego i nie ma kroku kalibracji, którego można by użyć.
- Same dane mogłyby być niezależnym sprawdzianem, skąd dokąd jeździ się w Łodzi. Dostępności dla Łodzi i warunków nie sprawdziłem.

## 3. Kolejność proponowana

1. `ride` po sieci z czasem auta, test 2 iteracji.
2. C3 (stałe trybów) już z tą poprawką, potem C4 i C5.
3. Po C5: cel trybów wg odległości i wybór planów wg liczników jako osobne decyzje.
