# D38b: dlaczego za mało ruchu na ulicach śródmieścia (2026-12-21, run d37c)

Pytanie użytkownika: dlaczego model ma za mało ruchu na ulicach miejskich (Mapa 2018: północ śródmieścia i Bałuty 0,72, wschód śródmieścia 0,74, Widzew 0,63; SMH: Retkinia PD18 0,26, PD26 0,35, PD27 0,33).
Skrypty poza repo: `output/d33/city38.py` (odcinki wg klas), `bad.py`, `bad_web.py` (mapy błędów).

## Co wykluczone

| Sprawdzenie | Wynik | Wniosek |
|---|---|---|
| Przekroje kontrolne (`screenlines.py`) | granica miasta −1,4%, kordon centrum (r 2,5 km) −9,6%, przekroje N-S −6,6%, E-W +0,9% | wjazd do miasta jest w porządku, brakuje głównie ruchu wewnątrz |
| Korki spychają ruch z tras | długość trasy w symulacji / trasa przy pustej sieci: mediana 0,998, > 1,2 tylko 4% (1 429 podróży mieszkańców autem) | trasy to praktycznie najkrótsze trasy swobodne |
| Ruch ucieka na ulice osiedlowe | residential = 7% pojazdokm w mieście (60% długości sieci) | nie |
| Ruch tylko przesunięty na ulice obok | suma w promieniu 1 km wokół odcinków < 0,5: mediana 0,78 (500 m: 0,68) | brakuje ruchu w całej okolicy, nie tylko na jednej ulicy |
| Za mało podróży mieszkańców | model 1,15 mln podróży/dobę wobec GUS 1,18 mln; kierowcy 45,1% wobec celu 46% | popyt mieszkańców zgodny z GUS |
| Przepustowość ulic miejskich | testowana w L8 (SPSA 814/1044/1074 poj./h/pas), bez poprawy (D14) | nie wracam |

## Gdzie jest niedobór (Mapa 2018, 2 910 odcinków w Łodzi)

| Klasa OSM | Odcinki | Suma model / mapa | Mediana | Odcinki < 0,5 | Udział tła na odcinku |
|---|---|---|---|---|---|
| motorway | 39 | 0,95 | 0,98 | 0% | 88% |
| primary | 645 | 0,97 | 0,92 | 2% | 26% |
| secondary | 861 | 0,88 | 0,82 | 10% | 16% |
| tertiary | 1 330 | 0,71 | 0,70 | 28% | 14% |

Niedobór dotyczy ulic zbiorczych (tertiary, secondary), a nie arterii. Wszystkie ulice miejskie mają w sieci tę samą prędkość swobodną (42,5 km/h), więc nie chodzi o prędkość.

## Najbardziej prawdopodobna przyczyna: brak ruchu wewnętrznego spoza ankiety GUS

Popyt w mieście to mieszkańcy (ankieta GUS) i dojeżdżający do pracy. Brakuje ruchu, którego ankieta gospodarstw domowych nie obejmuje: dostawczych, kurierów, taksówek, serwisów, jazd służbowych. Ten ruch miało pokrywać tło w grupie „Łódź heks–heks” (D6).

**Od d35b estymacja tła zeruje tę grupę.** Skala grup z NNLS (`background_od.py prior=all`):

| Macierz | gminy ŁOM | Łódź heks–heks | Przejazdy heks–heks/dobę |
|---|---|---|---|
| d33b | 57 | 29,9 | 14 147 |
| d35a | 130 | 1,6 | 518 |
| d35c, d35d | 204, 267 | 62,9, 40,5 | 13 042, 8 396 |
| d35b (baza D35), d36g, d37b, d37c | 575–1 009 | **0** | **0** |
| d37t30, d37tinf (warianty CV) | 814, 226 | 30,5, 20,5 | > 0 |

NNLS dopasowuje skale grup na 83 licznikach dopasowania, w większości poza miastem. Grupy „gminy ŁOM” i „heks–heks” obciążają podobne liczniki. NNLS wybiera jedną z nich: skala ŁOM rośnie do ×1000 i ta grupa zastępuje ruch wewnątrz miasta. Jej przejazdy jadą jednak arteriami do i z granicy, a nie ulicami zbiorczymi między dzielnicami. To pasuje do tabeli wyżej: arterie około 0,95, a ulice zbiorcze 0,71.

Ruch wewnątrz miasta spoza ankiety to w miastach zwykle co najmniej kilkanaście procent ruchu lekkiego. To ZAŁOŻENIE: udziału dla Łodzi nie mam, a źródło trzeba znaleźć przed testem.

## Inne czynniki (słabsze)

- **Mapa 2018 nie jest pomiarem**: pomiary są w ok. 155 miejscach, reszta odcinków dostała wartości ulic przyległych i z poprzedniej mapy (`docs/research/mapa_akustyczna_2018.md`). Do tego stan sprzed S14, kiedy więcej tranzytu szło przez miasto. Mierzalne punkty SMH 2022 też są jednak niskie: dopasowanie 0,88 średnio, walidacja mediana 0,82.
- **Al. Kościuszki**: model 7–12 tys./dobę na odcinkach, tab. 3 SMH 33,5 tys. Kamera (niedziela, 15 min) widziała 36% wjazdów z północnego wlotu, model 4%. Ta ulica ma niedobór niezależnie od źródła danych.
- **Sieć wydłuża drogę**: trasa jest 1,49 raza dłuższa niż linia prosta (mediana), a funkcja odległości celów zakłada 1,35. Wpływa to na długość podróży, nie na niedobór na ulicach.

## Propozycja testu (do decyzji)

1. W `background_od.py` dać grupie heks–heks dolne ograniczenie skali, zamiast pozwalać NNLS ją zerować. Opcja nowa, domyślnie bez zmian. Wybór wartości walidacją krzyżową na licznikach dopasowania (jak τ), bez patrzenia na walidację.
2. Sprawdzić `od_warnings.py` i run GHA 10%. Ocenić klasy ulic na Mapie 2018 i punkty SMH.
3. Koszt: ok. 1 godz. (estymacje po 1 min lokalnie, run 40 min na GHA).
