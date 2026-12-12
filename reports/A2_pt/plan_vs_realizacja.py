"""A2: czas przejazdu z rozkładu vs zrealizowany (easy-GTFS-RT, p50, 2026-12-08) per linia + pokrycie nagrania.
Wejście: data/raw/gtfs/lodz_tidy_2026-12-08.csv.gz (release lodz-realized-2026-12, lodz_tidy_2026-12-08.csv.gz), data/raw/gtfs ZDiT statyczny.
Uwaga: sched_seg_time_s ma rozdzielczość 60 s (GTFS), więc porównujemy sumy po linii, nie pojedyncze odcinki."""
import zipfile, json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = pd.read_csv("data/raw/gtfs/lodz_tidy_2026-12-08.csv.gz", low_memory=False)
z = zipfile.ZipFile("data/raw/gtfs/lodz_static_gtfs_2026-12-08.zip"); rd = lambda n: pd.read_csv(z.open(n), dtype=str, keep_default_na=False)
tr, rt, cd = rd("trips.txt"), rd("routes.txt"), rd("calendar_dates.txt")
on = set(cd.service_id[(cd.date == "20261208") & (cd.exception_type == "1")])
tr = tr[tr.service_id.isin(on)].merge(rt[["route_id", "route_short_name", "route_type"]], on="route_id")
sched_n = tr.groupby("route_short_name").size().rename("kursy_rozklad")
obs = d[d.service_date == "2026-12-08"].groupby(["route_short_name", "trip_id"]).trip_coverage.first().reset_index()
obs_n = obs.groupby("route_short_name").size().rename("kursy_nagrane")
obs_good = obs[obs.trip_coverage >= 0.5].groupby("route_short_name").size().rename("kursy_pokrycie50")
ok = d[(d.seg_status == "ok") & (d.sched_seg_time_s > 0) & d.seg_time_s.between(0, 1800)]
seg = ok.groupby("route_short_name").agg(odcinki=("seg_time_s", "size"), real_s=("seg_time_s", "sum"), rozklad_s=("sched_seg_time_s", "sum"))
t = pd.concat([sched_n, obs_n, obs_good, seg], axis=1).fillna(0)
t["udzial_nagrany"] = t.kursy_nagrane / t.kursy_rozklad
t["real_do_rozkladu"] = t.real_s / t.rozklad_s.replace(0, np.nan)
typ = tr.groupby("route_short_name").route_type.first().map({"0": "tramwaj", "3": "autobus"}).fillna("inne")
t["typ"] = typ
t.round(3).to_csv("reports/A2_pt/plan_vs_realizacja.csv")
use = t[(t.odcinki >= 100)]
s = dict(linie_rozklad=int((t.kursy_rozklad > 0).sum()), linie_z_nagraniem=int((t.kursy_nagrane > 0).sum()), kursy_rozklad=int(t.kursy_rozklad.sum()),
         kursy_nagrane=int(t.kursy_nagrane.sum()), kursy_pokrycie50=int(t.kursy_pokrycie50.sum()), linie_ratio=len(use),
         ratio_all=float(t.real_s.sum() / t.rozklad_s.sum()), ratio_median_line=float(use.real_do_rozkladu.median()),
         ratio_tram=float(t[t.typ == "tramwaj"].real_s.sum() / t[t.typ == "tramwaj"].rozklad_s.sum()),
         ratio_bus=float(t[t.typ == "autobus"].real_s.sum() / t[t.typ == "autobus"].rozklad_s.sum()),
         linie_ponizej_50pct_kursow=int(((t.udzial_nagrany < 0.5) & (t.kursy_rozklad > 0)).sum()), odcinki_ok=int(len(ok)),
         ratio_gt1_10=int((use.real_do_rozkladu > 1.10).sum()), ratio_lt1=int((use.real_do_rozkladu < 1).sum()))
json.dump(s, open("reports/A2_pt/plan_vs_realizacja_summary.json", "w"), indent=1); print(json.dumps(s, indent=1))

BG, FG, GR, AC, AC2 = "#11161c", "#e6e6e6", "#8892a0", "#4cc9f0", "#f72585"
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 6.4), facecolor=BG)
for a in (a1, a2):
    a.set_facecolor(BG); a.tick_params(colors=FG); a.grid(color=GR, alpha=0.2)
    for sp in a.spines.values(): sp.set_color(GR)
for typ_, col in (("autobus", AC), ("tramwaj", AC2)):
    u = use[use.typ == typ_]
    a1.hist(u.real_do_rozkladu.dropna(), bins=np.arange(0.8, 1.6, 0.025), color=col, alpha=0.75, label=f"{typ_} ({len(u)} linii)")
a1.axvline(1, color=FG, ls="--", lw=1); a1.set(xlabel="czas zrealizowany / z rozkładu (suma odcinków linii)", ylabel="liczba linii")
a1.set_title("Czas jazdy: zrealizowany vs rozkład", color=FG); a1.legend(facecolor=BG, edgecolor=GR, labelcolor=FG)
sc = t[t.kursy_rozklad > 0]
a2.scatter(sc.kursy_rozklad, sc.udzial_nagrany * 100, c=np.where(sc.typ == "tramwaj", AC2, AC), s=28)
a2.set(xlabel="kursy linii w rozkładzie (wtorek 2026-12-08)", ylabel="% kursów z nagraniem"); a2.set_ylim(-3, 105)
a2.set_title(f"Pokrycie nagrania: {s['kursy_nagrane']}/{s['kursy_rozklad']} kursów ({100*s['kursy_nagrane']/s['kursy_rozklad']:.0f}%)", color=FG)
for a in (a1, a2): a.xaxis.label.set_color(FG); a.yaxis.label.set_color(FG)
import textwrap
fig.text(0.02, 0.012, textwrap.fill(f"Jak czytać: lewy panel – jedna linia = jeden słupek; 1,0 = czas jak w rozkładzie, 1,1 = jazda o 10% dłuższa (tylko linie z ≥100 odcinków; suma po odcinkach z pomiarem, status ok, GTFS ma rozdzielczość 60 s). "
    "Prawy panel – punkt = linia; wysoko = prawie wszystkie kursy mają nagranie. "
    f"Razem zrealizowane/rozkład: {s['ratio_all']:.3f} (autobus {s['ratio_bus']:.3f}, tramwaj {s['ratio_tram']:.3f}). Źródło: easy-GTFS-RT, release lodz-realized-2026-12 (p50, tidy 2026-12-08), nagranie 06:00–22:00. Skrypt: reports/A2_pt/plan_vs_realizacja.py", 190),
    color=GR, fontsize=7.2, va="bottom", ha="left")
fig.subplots_adjust(bottom=0.17, top=0.92, wspace=0.18); fig.savefig("reports/A2_pt/plan_vs_realizacja.png", dpi=150, facecolor=BG)
