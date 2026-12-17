# A1h: Retkinia w dopasowaniu oraz mapy model kontra pomiary (2026-12-17)

## 1. Estymacja z punktami Retkinii (PD18, PD26, PD27) i bez nich

Pytanie: czy pomiary SMH 2022 sprzed otwarcia S14 Lublinek–Aleksandrów (krok 3 w [diagnoza_kordon.md](../diagnoza_kordon.md)) psują estymację tła. Ustawienia jak w a1g: lcv z `dcost`, heavy jak `a1c_c4` (τ 60, autobusy). Liczby pochodzą z estymacji, nie z runu MATSim. Pliki są w `output/a1i_od/`.

| %RMSE (FHWA), estymacja | lcv z Retkinią | lcv bez | heavy z Retkinią | heavy bez |
|---|---|---|---|---|
| wybór CV (τ, iteracje) | 15 min, 2 | 15 min, **7** | 60 min, 1 | 60 min, 1 |
| podróże tła / dobę | 379,8 tys. | 435,3 tys. | 62,6 tys. | 62,2 tys. |
| dopasowanie (bez Retkinii) | 21,9 | 14,1 | 20,6 | 20,7 |
| walidacja GPR | 39,6 | **40,0** | 28,8 | 28,8 |
| walidacja SMH | 42,9 | **45,6** | 35,8 | 35,8 |
| PD18 / PD26 / PD27 (model / pomiar) | 0,31 / 0,33 / 0,31 | 0,27 / 0,33 / 0,31 | 0,09 / 0,02 / 0,86 | 0,09 / 0,02 / 0,85 |

Wnioski:
- **Ciężkie: bez różnicy.** Tło w estymacji nie trafia na Retkinię ani z tymi punktami, ani bez nich: PD26 ma 0,02 w obu wariantach, bo żadna trasa ciężkich nie przechodzi tamtędy po domknięciu S14. Te punkty nie wpływają więc na macierz.
- **Lekkie: wyłączenie pogarsza walidację.** Bez tych trzech punktów walidacja krzyżowa (CV) wybiera 7 iteracji zamiast 2, a tło rośnie o 15%. Dopasowanie spada z 21,9 do 14,1%, ale walidacja rośnie: GPR z 39,6 do 40,0%, SMH z 42,9 do 45,6%. Punkty Retkinii działały jak hamulec przeuczenia, a nie jak źródło błędu.
- Pomiarów z Retkinii nie da się dopasować ani z nimi, ani bez nich (0,27–0,33). Brak ruchu w modelu nie wynika z estymacji, tylko z tego, że w sieci z S14 nikt tamtędy nie jedzie.

**Do decyzji:** zostawić PD18, PD26 i PD27 w dopasowaniu (rekomendacja), a w raportach walidacji oznaczać je jako pomiary sprzed S14.

## 2. Mapy model kontra pomiary (run a1g, seed 4711)

![Łódź, lekkie](mapa_lodz_lekkie.png)
![Łódź, ciężkie](mapa_lodz_ciezkie.png)
![Centrum, lekkie](mapa_centrum_lekkie.png)
![Centrum, ciężkie](mapa_centrum_ciezkie.png)

**Jak czytać wykres.** Każda plansza ma trzy panele w tym samym zasięgu.
- Lewy: natężenie modelu na drogach od trzeciorzędnych w górę, oba kierunki zsumowane (kolor i grubość linii). Skala jest logarytmiczna, taka sama jak w panelu środkowym.
- Środkowy: pomiary w tej samej skali. Kółko to GPR 2025, kwadrat to SMH 2022 (maj–czerwiec), kropka to przekrój mapy akustycznej 2018.
- Prawy: model / pomiar na skali logarytmicznej 0,25–4. Czerwony oznacza, że model daje za dużo, niebieski, że za mało, biały, że wynik się zgadza. Biała obwódka to punkt dopasowania estymacji tła, zielona to punkt walidacji. Arkusze centrum mają etykiety „nr stosunek”.

Szara linia to granica Łodzi. Lekkie z mapy 2018 to SDR minus ciężkie. Natężenia sieci pochodzą z jednego seeda, punkty ze średniej dwóch seedów (`reports/A1g/walidacja/`). Skrypt: `mapa_pomiary.py`.

Model / mapa 2018 wg odległości od centrum (punkt odniesienia: Piłsudskiego/Piotrkowska) i sektora:

| | n | lekkie | ciężkie |
|---|---|---|---|
| 0–2 km | 356 | 0,96 | 0,76 |
| 2–4 km | 948 | 0,85 | 0,62 |
| 4–7 km | 1062 | 0,86 | 0,60 |
| 7+ km | 544 | 0,87 | 0,93 |
| sektor N | 785 | **0,74** | **0,46** |
| sektor E | 508 | 0,85 | 0,96 |
| sektor S | 552 | **1,15** | 0,73 |
| sektor W | 1065 | 0,85 | 0,66 |

Obserwacje:
1. **Ciężkie w mieście: model prawie pusty.** Ciężarówki w modelu jadą ringiem (A1, S8, S14, A2), a w mieście mają 0,6–0,76 mapy 2018. Wyjątek stanowią główne osie (Trasa W-Z, Włókniarzy, Śmigłego-Rydza). Najgorzej jest na północy, w pasie 4–7 km (0,37). Pomiary pokazują 300–2000 ciężkich na dobę na większości arterii, w modelu jest tam głównie rozkład autobusów ZDiT. Brakuje ciężkich źródeł i celów w mieście (dostawy, budowy, strefy przemysłowe), a nie tranzytu.
2. **Asymetria północ–południe (lekkie).** Północ (Bałuty, Teofilów, Zgierska) ma 0,74, a południe (Pabianicka, Rzgowska, Rokicińska) 1,15. Za GPR na północy mamy nadmiar (Zgierz–A2 10107: 1,27; DK91y Emilia: 1,49), czyli ruch z północy jedzie do A2 i S14 zamiast wjeżdżać do Łodzi. Na południu odwrotnie: wjazdy z S8/A1 do miasta są przeładowane. Kierunek jest zgodny ze znanym nadmiarem na PD4 (Włókniarzy, 1,76).
3. **Centrum 0–2 km lekkie 0,96 na sumie, ale ulice siatki śródmieścia są niebieskie** (arkusz centrum). Suma trzyma się dzięki przeładowanym osiom (Mickiewicza/Piłsudskiego, Kościuszki). Model koncentruje ruch na kilku arteriach, a ulice zbiorcze są puste. To ten sam efekt co wcześniej (tertiary −31%).
4. **Retkinia i Polesie (zachód 2–7 km):** niebieskie, ale nie bardziej niż sektor N. Efekt S14 (punkty PD18 i PD26) jest lokalny i nie tłumaczy deficytu w całym mieście.
5. **SMH PD19, PD24 i PD25 (czerwone w ciężkich):** pomiar ma 24–34 ciężkich na dobę, a model dokłada tam autobusy z rozkładu. Prawdopodobnie kategorie SMH (kat. 2 i 3 hałasu) nie odpowiadają naszemu podziałowi lekkie/ciężkie dla autobusów. Do sprawdzenia przed dalszą pracą nad ciężkimi.

Wniosek do decyzji: najwięcej błędu dają **ciężkie w mieście** (obserwacja 1) i **rozkład lekkich między północ a południe** (obserwacja 2). Wiek pomiarów wobec S14 jest efektem lokalnym. Kandydaci na następny krok: popyt ciężkich wewnątrz miasta (strefy pracy, dostawy) albo diagnoza, dlaczego wjazdy północne są niedociążone (połączenia sieci, prędkości, punkty wjazdu stref).
