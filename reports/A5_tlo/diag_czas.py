"""A5 diagnosis: travel times simulated with the S2 constants vs GUS Mobilnosc 2024 (tab. 11, lodzkie) and vs the plans (A1b), and straight-line home-work distance vs random pairing.
usage: uv run python -I reports/A5_tlo/diag_czas.py <output_trips.csv.zst>"""
import io, json, sys, textwrap
import numpy as np, pandas as pd, zstandard
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding="utf-8")
t = pd.read_csv(io.BytesIO(zstandard.ZstdDecompressor().stream_reader(open(sys.argv[1], "rb")).read()), sep=";", low_memory=False)
t = t[t.person.astype(str).str.startswith("dp")].copy()
t["tt"] = pd.to_timedelta(t.trav_time).dt.total_seconds() / 60; t["km"] = t.euclidean_distance / 1000
E = [0, 5, 10, 15, 20, 25, 30, 40, 50, 60, 90, 120, 1e9]; L = ["≤5", "10", "15", "20", "25", "30", "40", "50", "60", "90", "120", ">120"]
sim = np.histogram(t.tt, E)[0] / len(t)
ref = json.load(open("reports/A1_plany_dnia/a1_walidacja.json", encoding="utf8"))
def find(x):
    for k, v in x.items():
        if k == "czas" and "gus" in v: return v
        if isinstance(v, dict) and (r := find(v)): return r
c = find(ref); gus, plan = np.array(c["gus"]), np.array(c["model"])
tv = lambda a: round(float(abs(a - gus).sum() / 2), 3)
w = t[t.start_activity_type.str.startswith("home") & t.end_activity_type.str.startswith("work")]; p = np.random.default_rng(1).permutation(len(w))
rnd = np.hypot(w.start_x.values - w.end_x.values[p], w.start_y.values - w.end_y.values[p]) / 1000
v = {m: round(float(q.km.sum() / q.tt.sum() * 60), 1) for m, q in t[t.km > .5].groupby("main_mode")}
res = dict(trips=len(t), tv_plan_vs_gus=tv(plan), tv_sim_vs_gus=tv(sim), share_over_40min=dict(gus=round(gus[7:].sum(), 3), plan=round(plan[7:].sum(), 3), sim=round(float(sim[7:].sum()), 3)), mean_min_sim=round(t.tt.mean(), 1), mean_min_plan=round(c["srednia_min"], 1),
           beeline_kmh_sim=v, beeline_kmh_plan=dict(car=23.1, ride=23.1, pt=15.0, bike=8.4, walk=3.5), home_work_km=dict(model=round(w.km.mean(), 2), random=round(rnd.mean(), 2)), car_mean_min=round(t[t.main_mode == "car"].tt.mean(), 1))
print(json.dumps(res, indent=1, ensure_ascii=False)); json.dump(res, open("reports/A5_tlo/diag_czas.json", "w", encoding="utf8"), indent=1, ensure_ascii=False)
BG, FG, GR = "#11161c", "#e6e6e6", "#8892a0"
fig, ax = plt.subplots(1, 2, figsize=(14, 5.8), facecolor=BG)
x = np.arange(12)
for i, (d, col, n) in enumerate(((gus, GR, "GUS 2024, łódzkie"), (plan, "#4cc9f0", "plany (założona prędkość)"), (sim, "#ffd166", "symulacja S2"))): ax[0].bar(x + .27 * (i - 1), d * 100, .26, color=col, label=n)
ax[0].set_xticks(x, L); ax[0].set_xlabel("czas podróży, górna granica klasy [min]"); ax[0].set_ylabel("% podróży"); ax[0].set_title("Czas podróży mieszkańców")
b = np.arange(0, 21, 1)
ax[1].hist(rnd, b, color=GR, alpha=.8, label=f"praca przydzielona losowo, średnia {rnd.mean():.1f} km"); ax[1].hist(w.km, b, histtype="step", color="#f72585", lw=2, label=f"model, średnia {w.km.mean():.1f} km")
ax[1].set_xlabel("dom–praca w linii prostej [km]"); ax[1].set_ylabel("podróże w próbce 10%"); ax[1].set_title("Odległość do pracy wobec losowej")
for a in ax:
    a.set_facecolor(BG); a.tick_params(colors=FG); a.grid(color=GR, alpha=.2, axis="y"); a.legend(facecolor=BG, edgecolor=GR, labelcolor=FG, fontsize=8)
    for q in (a.title, a.xaxis.label, a.yaxis.label): q.set_color(FG)
cap = ("Jak czytać: lewy – rozkład czasu podróży: szare = GUS Mobilność 2024 tabl. 11 (województwo, nie sama Łódź), niebieskie = plany dnia (odległość / założona prędkość), żółte = czas z symulacji po dopasowaniu trybów. Prawy – szare = te same domy i miejsca pracy połączone losowo, "
       "różowa linia = model; gdyby ludzie mieszkali bliżej pracy, różowa byłaby przesunięta w lewo. Źródło: run GHA 49166911681 (seed 4711). Skrypt: reports/A5_tlo/diag_czas.py")
fig.tight_layout(rect=(0, .1, 1, 1)); fig.text(.01, .01, textwrap.fill(cap, 205), color=GR, fontsize=7.5, va="bottom"); fig.savefig("reports/A5_tlo/diag_czas.png", dpi=130, facecolor=BG)
