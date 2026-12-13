"""Modal split of Lodz by source and composition of daily trips (GUS vs current model). Usage: uv run python reports/podzial_zadan/wykresy.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

OUT = Path(__file__).parent
plt.style.use("dark_background")
plt.rcParams.update({"font.size": 12, "figure.facecolor": "#14161a", "axes.facecolor": "#14161a", "savefig.facecolor": "#14161a"})
C = {"kierowca": "#e4572e", "samochód (razem)": "#c9705a", "pasażer": "#f3a683", "komunikacja": "#2e86de", "pieszo": "#27ae60",
     "rower": "#f1c40f", "inne": "#7f8c8d"}


def stack(ax, y, parts, colors, fmt, minw, h=0.62):
    x = 0
    for k, v in parts:
        ax.barh(y, v, left=x, color=colors[k], edgecolor="#14161a", height=h)
        if v >= minw:
            ax.text(x + v / 2, y, fmt(k, v), ha="center", va="center", fontsize=10.5, color="white" if k != "rower" else "black")
        x += v
    return x


# --- 1. modal split, % of trips -------------------------------------------------------------------------------------------
pct = lambda s, n: 100 * s / n
G = 3958088  # GUS 2024 tab. 13, lodzkie, trips per typical working day
gus = [("kierowca", pct(1894401, G)), ("pasażer", pct(484658, G)), ("komunikacja", pct(284751 + 56682 + 52622, G)),
       ("pieszo", pct(811805, G)), ("rower", pct(204421, G))]
gus.append(("inne", 100 - sum(v for _, v in gus)))
b21 = [("kierowca", 65.18), ("pasażer", 5.49), ("komunikacja", 9.00 + 6.36 + 0.24 + 0.23 + 0.21), ("pieszo", 10.80), ("rower", 1.35)]
b21.append(("inne", 100 - sum(v for _, v in b21)))
rows = [
    ("Łódź 1995\n(badanie)", [("samochód (razem)", 20), ("komunikacja", 52), ("pieszo", 27), ("rower", 1)]),
    ("Łódź 2013\n(badanie)", [("samochód (razem)", 24.6), ("komunikacja", 45.5), ("pieszo", 27.4), ("rower", 1.8), ("inne", 0.7)]),
    ("Łódź 2015\n(GUS pilotaż, 16+)", [("samochód (razem)", 42.1), ("komunikacja", 35.1 + 4.3 + 2.3), ("pieszo", 10.8), ("rower", 3.9), ("inne", 1.6)]),
    ("Łódź 2021\n(MGR, pandemia)", b21),
    ("woj. łódzkie 2024\n(GUS)", gus),
    ("Cel do modelu\n(S2, od 13.12.2026)", [("kierowca", 46), ("pasażer", 12), ("komunikacja", 20), ("pieszo", 16), ("rower", 6)]),
]
fig, ax = plt.subplots(figsize=(13, 8.6))
for i, (_, p) in enumerate(rows):
    assert sum(v for _, v in p) <= 100.11  # published 2015 shares are rounded
    stack(ax, i, p, C, lambda k, v: f"{v:.0f}%", 2.5)
ax.axhline(len(rows) - 1.5, color="#888", ls="--", lw=1)
ax.set_yticks(range(len(rows)), [r[0] for r in rows]); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("% podróży w dniu roboczym")
ax.set_title("Czym podróżują mieszkańcy: Łódź i województwo", fontsize=16, loc="left", pad=44)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in C.values()], C.keys(), ncol=7, loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, fontsize=10)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
fig.text(0.02, 0.015, "Jak czytać: jeden pasek = jedno badanie, 100% = wszystkie podróże w dniu roboczym; kolor = środek transportu. Badania 1995, 2013 i 2015 nie dzielą aut na kierowcę i pasażera.\n"
         "Badania mają różne metody i obszary, więc różnic między paskami nie wolno brać za czysty trend. Rok 2014 pominięty: można było wskazać kilka środków w jednej podróży (suma 112%).\n"
         "GUS liczy podróż przy każdym użytym środku, nie podaje osobno tramwaju (może być w „inne”). Dolny pasek to ZAŁOŻENIE, nie pomiar.\n"
         "Źródło: Wójcik 2020, rozdz. 5 (badania 1995, 2013, 2015); Wiśniewski i in. 2023, MGR 31(1), tab. 3 (2021); GUS Mobilność 2024 tabl. 13. Skrypt: reports/podzial_zadan/wykresy.py", fontsize=8.8, color="#bbb")
fig.subplots_adjust(left=0.15, right=0.98, top=0.86, bottom=0.2)
fig.savefig(OUT / "podzial_modalny.png", dpi=150)

# --- 2. where the trips come from -----------------------------------------------------------------------------------------
N6 = 637385  # residents 6+, scenarios/lodz/demand/population_lodz.csv
T = N6 * G / 2146153 / 1e3  # thousand trips; GUS tab. 4: 2,146,153 persons 6+
k = T / G
dest = [("powrót do domu", 1821857), ("praca", 781612), ("szkoła", 265724), ("zakupy", 148859 + 294342), ("podwożenie", 186954), ("rekreacja", 114002),
        ("odwiedziny", 94997), ("zdrowie i usługi", 83930 + 35132)]
dest.append(("inne", G - sum(v for _, v in dest)))
Dc = dict(zip([d[0] for d in dest], ["#566573", "#8e44ad", "#2980b9", "#d35400", "#16a085", "#c0392b", "#b7950b", "#2471a3", "#7f8c8d"]))
# current 10% plans x10 (plans_l8_N1_10pct), thousand trips
work, out, work_l, out_l = 312.18, 27.32, 187.20, 0
model = [("auto: praca i powrót", work + out), ("auto: inne wyjścia i powrót", work_l)]
have = sum(v for _, v in model)
drv = gus[0][1] / 100 * T
model += [("brak w modelu", T - have)]
Mc = {"auto: praca i powrót": "#e4572e", "auto: inne wyjścia i powrót": "#f08a5d", "brak w modelu": "#2c3138"}
fig, (a, b) = plt.subplots(2, 1, figsize=(14, 10.6), gridspec_kw={"height_ratios": [3, 1.15], "hspace": 0.55})
lab = lambda n: (lambda kk, v: f"{kk.replace(' i powrót', chr(10) + 'i powrót').replace('powrót do', 'powrót' + chr(10) + 'do') if n else kk}\n{v:.0f} tys.")
stack(a, 0, [(d, v * k) for d, v in dest], Dc, lab(1), 60)
x = 0
small = []
for d, v in dest:  # narrow segments: number inside, names in one line below
    if v * k < 60:
        a.text((x + v / 2) * k, 0, f"{v * k:.0f}", ha="center", va="center", fontsize=10.5, color="white"); small.append(d)
    x += v
a.text(T, 0.44, "wąskie pola od lewej: " + ", ".join(small), ha="right", va="center", fontsize=10.5)
stack(a, 1, [(m, v / 100 * T) for m, v in gus], C, lab(0), 34)
stack(a, 2, model, Mc, lab(1), 30)
a.plot([drv, drv], [0.69, 2.4], color="white", ls=":", lw=1.5)
a.text(drv + 6, 2.42, f"kierowcy wg GUS: {drv:.0f} tys.", fontsize=10, va="center")
a.set_yticks([0, 1, 2], ["PO CO?\n(cel podróży, GUS)", "CZYM?\n(środek, GUS)", "CO JEST\nW MODELU DZIŚ?"]); a.set_ylim(2.6, -0.5); a.set_xlim(0, T); a.set_xlabel("tys. podróży mieszkańców Łodzi w dniu roboczym")
a.set_title(f"Mieszkańcy Łodzi: 637 tys. osób od 6 lat × 1,84 podróży = ok. {T / 1e3:.2f} mln podróży na dobę".replace('1.', '1,'), fontsize=15, loc="left", pad=12)
veh = [("mieszkańcy Łodzi", have), ("przyjeżdżający do pracy", 71.26), ("tło lekkie", 445.36), ("ciężarowe", 65.35)]
Vc = {"mieszkańcy Łodzi": "#e4572e", "przyjeżdżający do pracy": "#9b59b6", "tło lekkie": "#5d6d7e", "ciężarowe": "#b9770e"}
s = stack(b, 0, veh, Vc, lambda kk, v: f"{kk.replace('ciężarowe', 'ciężkie').replace('przyjeżdżający do pracy', 'dojazdy' + chr(10) + 'spoza Łodzi')}\n{v:.0f} tys.", 60)
b.set_yticks([0], ["POJAZDY\nW MODELU"]); b.set_xlim(0, T); b.set_xlabel("tys. przejazdów pojazdów na dobę (cały obszar modelu)")
b.set_title(f"Osobny rachunek: wszystkie przejazdy pojazdów w modelu = {s / 1e3:.2f} mln".replace('1.', '1,'), fontsize=14, loc="left", pad=10)
for x in (a, b):
    for q in ("top", "right", "left"): x.spines[q].set_visible(False)
fig.text(0.02, 0.012, "Jak czytać: trzy górne paski to ta sama liczba podróży podzielona na trzy sposoby; granice pasków nie łączą się w pionie (GUS nie krzyżuje celu ze środkiem transportu).\n"
         f"Podróż = jedno przemieszczenie z celem, dom–praca i praca–dom to dwie podróże. Model ma {have:.0f} tys. przejazdów autem ({100 * have / T:.0f}%), GUS daje {drv:.0f} tys. kierowców ({gus[0][1]:.0f}%).\n"
         "Szary „brak w modelu” to głównie piesi, pasażerowie, komunikacja i rower. Dolny pasek liczy pojazdy, także spoza Łodzi, więc podobna suma jest przypadkowa.\n"
         "ZAŁOŻENIE: Łódź ma ruchliwość i cele jak całe województwo. Źródło: GUS Mobilność 2024 tabl. 4, 9, 13; plany plans_l8_N1_10pct × 10. Skrypt: reports/podzial_zadan/wykresy.py", fontsize=8.8, color="#bbb")
fig.subplots_adjust(left=0.12, right=0.98, top=0.94, bottom=0.155)
fig.savefig(OUT / "skad_podroze.png", dpi=150)
print(f"T={T:.1f} have={have:.1f} share={100*have/T:.1f}% drivers={drv:.1f} missing={T-have:.1f} vehicles={s:.1f}", [(m, round(v, 1), round(v/100*T)) for m, v in gus], [(d, round(100*v/G, 1), round(v*k)) for d, v in dest], b21)
