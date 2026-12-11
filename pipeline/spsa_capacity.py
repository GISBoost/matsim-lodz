"""M2 (L8): SPSA calibration of urban capacity per lane (He et al. 2020, Transport Policy 101; Spall 1998).

Parameters theta = capacity [veh/h/lane] of speed_group E primary, secondary, tertiary (start = D11/HCM 855, 855, 760,
bounds 570-1160: HCM s0=1900 x g/C 0.30-0.61, upper end ~ SUMO Duesseldorf median 1164, Rakow et al. 2021).
Objective = %RMSE (FHWA) of daily volumes on the FIT half of the 2018 map sections (spatial 2 km blocks, seed 5,
scenarios/lodz/validation/split_2018.csv). The TEST half, GPR/SMH counts and SMH tab. 3 are never used here.
One evaluation = MATSim 10% warm-started from a finished run's output plans, ITERS iterations, same seed for the +/- pair
(common random numbers). Every evaluation is appended to <out>/evals.csv, so a stopped run resumes where it ended.

Usage (from repo root): uv run python -W ignore pipeline/spsa_capacity.py <out_dir> <warm_run_dir> [K=8] [ITERS=20] [final=1] [test=1]
  final=0: skip the evaluation of the final theta (first of two chained GitHub Actions jobs).
  test=1: one evaluation of the start point with 2 iterations (config check), nothing else.
"""
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import zstandard

OUT, WARM = Path(sys.argv[1]), Path(sys.argv[2])
opt = dict(a.split("=") for a in sys.argv[3:])
K, ITERS, TEST = int(opt.get("K", 8)), int(opt.get("ITERS", 20)), opt.get("test") == "1"
OUT.mkdir(parents=True, exist_ok=True)
JAVA = os.environ.get("JAVA", r"C:\Program Files\java25\bin\java.exe")  # GitHub Actions: JAVA=java
JAR = "matsim/matsim-example-project-0.0.1-SNAPSHOT.jar"
BASE_NET = "scenarios/lodz/network_l8_n1.xml.gz"
THETA0, LO, HI = np.array([855.0, 855.0, 760.0]), 570.0, 1160.0
SCALE = 1000.0  # SPSA works on theta / SCALE
C0, A_STAB, ALPHA, GAMMA = 0.08, 2.0, 0.602, 0.101  # perturbation +/- 80 veh/h/lane at k=0 (~10%, Wei et al. 2025 delta 0.1-0.15)
SEED = 4711

# --- 2018 sections: fit / test split by 2 km blocks (written once, then reused) --------------------------------------
split_f = Path("scenarios/lodz/validation/split_2018.csv")
m18 = pd.read_csv("scenarios/lodz/validation/walidacja_2018.csv", keep_default_na=False, dtype={"oid": str})
m18 = m18[(m18.links != "") & m18.in_city.astype(str).eq("True")].copy()
if not split_f.exists():
    blocks = (m18.x // 2000).astype(int).astype(str) + "_" + (m18.y // 2000).astype(int).astype(str)
    ub = np.random.default_rng(5).permutation(sorted(blocks.unique()))
    fit_blocks = set(ub[: len(ub) // 2])
    pd.DataFrame({"oid": m18.oid, "part": np.where(blocks.isin(fit_blocks), "fit", "test")}).to_csv(split_f, index=False, lineterminator="\n")
part = pd.read_csv(split_f, dtype={"oid": str}).set_index("oid").part
m18["part"] = m18.oid.map(part)
FIT = m18[m18.part == "fit"]


def volumes(run):
    """Vehicles per link in the last iteration x 1/flowCapacityFactor (same rule as walidacja_lodz.volumes)."""
    pat = re.compile(r'type="entered link" link="([^"]+)"')
    v = {}
    with zstandard.ZstdDecompressor().stream_reader(open(run / "output_events.xml.zst", "rb")) as f:
        for line in io.TextIOWrapper(f, encoding="utf-8"):
            m = pat.search(line)
            if m:
                v[m[1]] = v.get(m[1], 0) + 1
    return {k: x / 0.1 for k, x in v.items()}


def pct_rmse(v, q):
    m = np.array([sum(v.get(l, 0) for l in s.split()) for s in q.links])
    o = q.sdr.to_numpy(float)
    return float(np.sqrt(((m - o) ** 2).mean()) / o.mean() * 100)


def evaluate(theta, tag):
    done = {r["tag"]: r for r in csv.DictReader(open(OUT / "evals.csv"))} if (OUT / "evals.csv").exists() else {}
    if tag in done:
        return float(done[tag]["fit_pct_rmse"])
    run = Path("output/spsa") / tag
    net = Path("output/spsa") / f"{tag}_net.xml.gz"
    subprocess.run(["uv", "run", "python", "pipeline/net_capacity.py", BASE_NET, str(net), *map(str, theta)], check=True)
    shutil.rmtree(run, ignore_errors=True)
    cmd = [JAVA, "-Xmx9g", "-jar", JAR, "run", "--config", "scenarios/lodz/config_10pct.xml", "--output", str(run),
           "--iterations", str(2 if TEST else ITERS), f"--config:global.randomSeed={SEED}",
           f"--config:network.inputNetworkFile={net.resolve()}",
           f"--config:plans.inputPlansFile={(WARM / 'output_plans.xml.zst').resolve()}",
           "--config:vehicles.vehiclesFile=plans_l8_N1_10pct_vehicles.xml.gz",
           *[f"--config:{m}.numberOfThreads={os.environ['THREADS']}" for m in ("global", "qsim") if "THREADS" in os.environ]]
    with open(f"{run}.log", "w") as log:
        subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT)
    v = volumes(run)
    stuck = sum(1 for _ in re.finditer(r"stuck", (run / "logfile.log").read_text(encoding="utf-8", errors="ignore")))
    f, t = pct_rmse(v, FIT), pct_rmse(v, m18[m18.part == "test"])
    new = not (OUT / "evals.csv").exists()
    with open(OUT / "evals.csv", "a", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        if new:
            w.writerow(["tag", "primary", "secondary", "tertiary", "fit_pct_rmse", "test_pct_rmse", "stuck_lines_in_log"])
        w.writerow([tag, *np.round(theta, 1), round(f, 2), round(t, 2), stuck])
    shutil.rmtree(run, ignore_errors=True)  # ~1 GB each; volumes are in evals.csv
    net.unlink(missing_ok=True)
    print(tag, np.round(theta), f"fit {f:.2f}% test {t:.2f}%", flush=True)
    return f


if TEST:
    evaluate(THETA0, "test2")
    sys.exit()

rng = np.random.default_rng(SEED)
x = THETA0 / SCALE
a = None
hist = []
for k in range(K):
    ck = C0 / (k + 1) ** GAMMA
    delta = rng.choice([-1.0, 1.0], size=3)
    xp, xm = np.clip(x + ck * delta, LO / SCALE, HI / SCALE), np.clip(x - ck * delta, LO / SCALE, HI / SCALE)
    yp, ym = evaluate(xp * SCALE, f"k{k}_plus"), evaluate(xm * SCALE, f"k{k}_minus")
    g = (yp - ym) / ((xp - xm) + 1e-12)  # elementwise, = (yp - ym) / (2 ck delta) inside bounds
    if a is None:  # first step moves the largest parameter by ~0.1 (100 veh/h/lane): Spall 1998 gain rule
        a = 0.1 * (1 + A_STAB) ** ALPHA / max(np.abs(g).max(), 1e-9)
    ak = a / (k + 1 + A_STAB) ** ALPHA
    x = np.clip(x - ak * g, LO / SCALE, HI / SCALE)
    hist.append({"k": k, "y_plus": yp, "y_minus": ym, "grad": g.round(3).tolist(), "theta": (x * SCALE).round(1).tolist()})
    (OUT / "spsa.json").write_text(json.dumps({"theta0": THETA0.tolist(), "iters": ITERS, "hist": hist}, indent=1), encoding="utf-8")
    print(f"k={k} theta={np.round(x * SCALE)}", flush=True)
if opt.get("final", "1") == "1":
    evaluate(x * SCALE, "final")
