"""A2: czasy podróży komunikacją 7:30 w modelu (SwissRailRaptor na scenarios/lodz_pt) vs niezależny planer R5 (easy-R5).

Etapy (z cache w work/): 1) próba 30 par dom-praca w Łodzi z planów, 2) MATSim: 4 odjazdy 7:30-7:39 na parę, trasowanie w iteracji 0,
3) R5 (jar 7.6 i JDK 21 z easy-R5, macierz 30x30, okno 7:30-7:40, P50), 4) porównanie, wykres i tabela.
Użycie: uv run python pipeline/pt_czasy.py [--seed 1] [--n 30]. Wymaga: scenarios/lodz_pt (build_lodz_pt.sh), data/raw/osm/lodzkie-*.osm.pbf, easy-R5 (EASY_R5).
Plan -> plik: reports/A2_pt/pt_czasy.csv, pt_czasy.png"""
import argparse, gzip, json, os, shutil, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd
from pyproj import Transformer
from lxml import etree

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=30); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--day", default="2026-12-08")
a = ap.parse_args()
EASY = Path(os.environ.get("EASY_R5", "C:/Users/Michal/Desktop/easy/easy-R5"))
R5HOME = Path(os.environ.get("R5HOME", "C:/Users/Michal/easy-r5"))
JAVA = os.environ.get("JAVA", "C:/Program Files/java25/bin/java.exe")
JAR = "matsim/matsim-example-project-0.0.1-SNAPSHOT.jar"
W = Path("output/pt_czasy").resolve(); W.mkdir(parents=True, exist_ok=True)
OUT = Path("reports/A2_pt"); OUT.mkdir(parents=True, exist_ok=True)
DEPS = [7 * 3600 + 30 * 60 + k * 180 for k in range(4)]  # 7:30, 7:33, 7:36, 7:39
T4326 = Transformer.from_crs(2180, 4326, always_xy=True)

# 1) pairs ---------------------------------------------------------------
meta = pd.read_csv("scenarios/lodz/plans_l8p_N1_10pct_meta.csv", usecols=["person", "kind", "home_x", "home_y", "work_x", "work_y"])
meta = meta[meta.kind == "resident"].dropna()
city = gpd.read_file("scenarios/lodz/area/gmina.geojson").to_crs(2180).geometry.union_all()
import shapely
meta = meta[shapely.contains_xy(city, meta.home_x.values, meta.home_y.values) & shapely.contains_xy(city, meta.work_x.values, meta.work_y.values)]
d = np.hypot(meta.work_x - meta.home_x, meta.work_y - meta.home_y)
meta = meta[(d > 3000) & (d < 15000)]
pairs = meta.sample(a.n, random_state=a.seed).reset_index(drop=True)
pairs["pair"] = range(len(pairs)); pairs["dist_m"] = np.hypot(pairs.work_x - pairs.home_x, pairs.work_y - pairs.home_y)
print("pairs:", len(pairs), "straight distance median m:", round(pairs.dist_m.median()))

# 2) MATSim --------------------------------------------------------------
def hms(s): return "%02d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60)
plans = W / "plans_pt_czasy.xml"
with open(plans, "w", encoding="utf8") as f:
    f.write('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE population SYSTEM "http://www.matsim.org/files/dtd/population_v6.dtd">\n<population>\n')
    for r in pairs.itertuples():
        for k, t in enumerate(DEPS):
            f.write(f'<person id="q{r.pair}_{k}"><attributes><attribute name="subpopulation" class="java.lang.String">person</attribute></attributes>'
                    f'<plan selected="yes"><activity type="home" x="{r.home_x:.1f}" y="{r.home_y:.1f}" end_time="{hms(t)}"/><leg mode="pt"/>'
                    f'<activity type="work" x="{r.work_x:.1f}" y="{r.work_y:.1f}"/></plan></person>\n')
    f.write("</population>\n")
out = W / "matsim"
if not (out / "output_plans.xml.zst").exists():
    t0 = time.time()
    cmd = [JAVA, "-Xmx6g", "-jar", JAR, "run", "--config", "scenarios/lodz_modes/config_test.xml", "--output", str(out.relative_to(Path.cwd())), "--iterations", "0",
           f"--config:plans.inputPlansFile={plans.resolve().as_posix()}", "--config:network.inputNetworkFile=../lodz_pt/network_pt.xml.gz",
           "--config:transit.transitScheduleFile=../lodz_pt/transitSchedule.xml.gz", "--config:transit.vehiclesFile=../lodz_pt/transitVehicles.xml.gz",
           "--config:controller.writeEventsInterval=0"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (W / "matsim.log").write_text(r.stdout + r.stderr, encoding="utf8")
    assert (out / "output_plans.xml.zst").exists(), "MATSim failed, see " + str(W / "matsim.log")
    print("MATSim %.0f s" % (time.time() - t0))
import zstandard
rows = []
with zstandard.ZstdDecompressor().stream_reader(open(out / "output_plans.xml.zst", "rb")) as f:
    for _, p in etree.iterparse(f, tag="person"):
        pid = p.get("id"); pr, k = pid[1:].split("_")
        sel = [x for x in p.findall("plan") if x.get("selected") == "yes"][0]
        legs = sel.findall("leg"); modes = [l.get("mode") for l in legs]
        def sec(s): h, m, ss = map(int, s.split(":")); return h * 3600 + m * 60 + ss
        dep = sec(sel.find("activity").get("end_time")); end = sec(legs[-1].get("dep_time")) + sec(legs[-1].get("trav_time"))
        rows.append(dict(pair=int(pr), k=int(k), model_s=end - dep, pt_legs=modes.count("pt"), modes="+".join(modes)))
        p.clear()
mm = pd.DataFrame(rows)
mm["has_pt"] = mm.pt_legs > 0

# 3) R5 -------------------------------------------------------------------
sys.path.insert(0, str(EASY))
from easy_r5.core import java_env, job_spec, network_cache, pins, runner
class FB:
    def isCanceled(self): return False
    def __getattr__(self, n): return (lambda *a, **k: None) if not n.startswith("_") else (_ for _ in ()).throw(AttributeError(n))
fb = FB()
r5w = W / "r5"; r5w.mkdir(exist_ok=True)
gdir = r5w / "gtfs"; gdir.mkdir(exist_ok=True)
if not list(gdir.glob("*.zip")):
    subprocess.run(["uv", "run", "python", "-I", "pipeline/pt_fix_gtfs.py", "data/raw/gtfs/lodz_static_gtfs_2026-12-08.zip", str(gdir / "zdit.zip")], check=True, capture_output=True)
    subprocess.run(["uv", "run", "python", "-I", "pipeline/rail_cut.py", "data/raw/gtfs/polish_trains_2026-12-12.zip", str(gdir / "rail.zip"), "20261215", "20261208"], check=True, capture_output=True)
osm = sorted(Path("data/raw/osm").glob("lodzkie-*.osm.pbf"))[0].resolve()
jar = R5HOME / "r5-v7.6-all.jar"
env = java_env.resolve_env({"jdk_path": str(next(R5HOME.glob("jdk-21*")) / "bin" / "java.exe"), "r5_jar_path": str(jar), "runner_mode": "compiled",
        "runner_class_dir": str(R5HOME / "runner_cache"), "runner_source_path": str(EASY / "easy_r5/java" / pins.RUNNER_SOURCE_FILENAME)})
gz = sorted(gdir.glob("*.zip"))
key = network_cache.cache_key(osm, [g.resolve() for g in gz], pins.R5_VERSION)
cache = network_cache.cache_dir(r5w / "netcache", key); dat = network_cache.network_dat(cache)
if not network_cache.is_complete(cache):
    cache.mkdir(parents=True, exist_ok=True); tmp = r5w / "build"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
    job = job_spec.build_build_job(str(osm), [str(g.resolve()) for g in gz], str(dat), str(network_cache.network_json(cache)))
    t0 = time.time()
    runner.run_job(java_env.build_java_command(env, "-Xmx10240m", job_spec.write_job(job, tmp)), fb, cwd=tmp, stderr_log=tmp / "build.log", r5_version=pins.R5_VERSION)
    print("R5 network %.0f s" % (time.time() - t0))
o_csv, d_csv, res_csv = r5w / "origins.csv", r5w / "dests.csv", r5w / "tt.csv"
lon, lat = T4326.transform(pairs.home_x.values, pairs.home_y.values); pd.DataFrame(dict(id=pairs.pair, lon=lon, lat=lat)).to_csv(o_csv, index=False)
lon, lat = T4326.transform(pairs.work_x.values, pairs.work_y.values); pd.DataFrame(dict(id=pairs.pair, lon=lon, lat=lat)).to_csv(d_csv, index=False)
if not res_csv.exists():
    tmp = r5w / "job"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
    job = job_spec.build_matrix_job(network=str(dat), origins_csv=str(o_csv), destinations_csv=str(d_csv), origin_range=None, date=a.day,
        departure_time="07:30", time_window_minutes=10, percentiles=[50], max_trip_duration_minutes=150, max_walk_time_minutes=30,
        walk_speed_kmh=1.23 * 3.6, bike_speed_kmh=12.0, max_rides=4, monte_carlo_draws=20, access_modes=["WALK"], egress_modes=["WALK"],
        direct_modes=["WALK"], transit_modes=["TRAM", "SUBWAY", "RAIL", "BUS", "FERRY", "CABLE_CAR", "GONDOLA", "FUNICULAR"],
        write_unreachable=True, out_csv=str(res_csv))
    runner.run_job(java_env.build_java_command(env, "-Xmx10240m", job_spec.write_job(job, tmp)), fb, cwd=tmp, stderr_log=tmp / "stderr.log", r5_version=pins.R5_VERSION)
rr = pd.read_csv(res_csv); rr = rr[rr.from_id == rr.to_id].rename(columns={"from_id": "pair"})
col = [c for c in rr.columns if c.startswith("travel_time")][0]
rr["r5_s"] = rr[col] * 60.0  # R5 matrix reports minutes

# 4) compare ---------------------------------------------------------------
g = mm.groupby("pair").agg(model_s=("model_s", "median"), has_pt=("has_pt", "mean"), modes=("modes", "first")).reset_index()
c = pairs[["pair", "dist_m"]].merge(g, on="pair").merge(rr[["pair", "r5_s"]], on="pair", how="left")
c["model_min"] = c.model_s / 60; c["r5_min"] = c.r5_s / 60
c["ratio"] = c.model_min / c.r5_min; c["err_pct"] = (c.ratio - 1) * 100
c["within20"] = c.err_pct.abs() <= 20
c.round(2).to_csv(OUT / "pt_czasy.csv", index=False)
ok = c.dropna(subset=["r5_min"])
s = dict(n=len(c), n_r5=len(ok), within20=int(ok.within20.sum()), median_err_pct=float(ok.err_pct.median()), mape=float(ok.err_pct.abs().mean()),
         r2=float(np.corrcoef(ok.model_min, ok.r5_min)[0, 1] ** 2), model_no_pt=int((c.has_pt < 0.5).sum()), r5_unreachable=int(c.r5_min.isna().sum()))
json.dump(s, open(OUT / "pt_czasy_summary.json", "w"), indent=1); print(json.dumps(s, indent=1))

# 5) chart (dark) ------------------------------------------------------------
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
BG, FG, GR, AC, AC2 = "#11161c", "#e6e6e6", "#8892a0", "#4cc9f0", "#f72585"
fig, ax = plt.subplots(figsize=(8.4, 8.6), facecolor=BG); ax.set_facecolor(BG)
mx = float(np.nanmax([c.model_min.max(), c.r5_min.max()])) * 1.05
xs = np.linspace(0, mx, 10)
ax.fill_between(xs, xs * 0.8, xs * 1.2, color=AC, alpha=0.12, label="±20% od R5")
ax.plot(xs, xs, color=GR, lw=1, ls="--", label="model = R5")
ax.scatter(c.r5_min, c.model_min, c=np.where(c.within20, AC, AC2), s=46, zorder=3)
for r in c[~c.within20].itertuples():
    ax.annotate(f"{r.pair}", (r.r5_min, r.model_min), color=AC2, fontsize=8, xytext=(4, 4), textcoords="offset points")
ax.set(xlim=(0, mx), ylim=(0, mx), xlabel="czas R5, P50 [min] (okno 7:30–7:40, MC 20)", ylabel="czas modelu, mediana 4 odjazdów 7:30–7:39 [min]")
ax.set_title(f"Czas podróży komunikacją, {s['n']} par dom–praca w Łodzi: {s['within20']}/{s['n_r5']} w ±20%", color=FG, fontsize=12)
ax.xaxis.label.set_color(FG); ax.yaxis.label.set_color(FG); ax.tick_params(colors=FG)
for sp in ax.spines.values(): sp.set_color(GR)
ax.grid(color=GR, alpha=0.2); leg = ax.legend(facecolor=BG, edgecolor=GR, labelcolor=FG, loc="upper left")
fig.text(0.02, 0.012, (f"Jak czytać: punkt = jedna para dom–praca z planów (l8p 10%), oś X = niezależny planer R5 7.6 (easy-R5), oś Y = model (SwissRailRaptor, scenarios/lodz_pt).\n"
    f"Pas = ±20%. Różowe punkty wychodzą poza pas (numery par w pt_czasy.csv). Mediana błędu {s['median_err_pct']:+.1f}%, MAPE {s['mape']:.1f}%, R² {s['r2']:.2f}. Czas = dojście + oczekiwanie + jazda.\n"
    "Źródło: GTFS ZDiT 2026-12-08 + kolej (Kuranowski, wtorek 2026-12-15 jako 2026-12-08). Skrypt: pipeline/pt_czasy.py"),
    color=GR, fontsize=7.2, va="bottom", ha="left")
fig.subplots_adjust(bottom=0.14, top=0.94); fig.savefig(OUT / "pt_czasy.png", dpi=150, facecolor=BG)
