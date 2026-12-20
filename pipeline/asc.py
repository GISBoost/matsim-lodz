"""A4: calibration of mode constants (ASC) of config_10pct.xml to a target modal split of residents (person ids 'dp*').
update (one round): ASC_m += ln(target_m / share_m) - ln(target_walk / share_walk), walk stays 0. No matsim-tools.
Warm start: only the SELECTED plan of every person goes to the next round, scores dropped (the other plans were scored with old constants).
  uv run python -I pipeline/asc.py selftest
  uv run python -I pipeline/asc.py run --target S2 --state state --first 1 --last 4 --iterations 50 [--plans f] [--vehicles f] [--set key=value ...]
  uv run python -I pipeline/asc.py run --target S2 --state state --confirm --seed 1 --iterations 50     (constants from state, no update)"""
import argparse, csv, gzip, io, json, math, os, re, subprocess, sys
from pathlib import Path

TARGETS = {"S2": dict(car=46, ride=12, pt=20, walk=16, bike=6),  # current target, user decision D16 (DECISIONS.md)
           "S": dict(car=42, ride=11, pt=25, walk=18, bike=4), "B2021": dict(car=66, ride=6, pt=16, walk=11, bike=1)}  # earlier targets
# D36: ring residents (ids dR...), % of trips: GUS Mobilność 2024 tabl. 13, łódzkie minus Łódź (S2 x 1 175 338 trips), five modes normalised.
# ZAŁOŻENIE: the ŁOM ring travels like the rest of the voivodeship outside Łódź. No traffic counts used.
RING = dict(car=51.7, ride=13.1, pt=6.1, walk=23.8, bike=5.3)
START = dict(car=-0.53, ride=-1.24, pt=0.40, bike=-1.35, walk=0.0)  # config_10pct.xml (Berlin 6.3 starting values)
TOL_PP = 0.5
# D20: form of utility of MATSim Open Berlin 7.0 (Rakow 2026, tab. 9.1: performing, bike, ride, taste sigmas estimated jointly on SrV 2018).
# marginalUtilityOfMoney keeps our 55 zl/h (5.501 / 55); sigmas are transferred from Berlin (ZAŁOŻENIE, no Polish estimate). Module modeTaste: MatsimModelImplementation.java
BERLIN7 = [('<param name="performing" value="6.88" />', '<param name="performing" value="5.501" />'),
           ('<param name="marginalUtilityOfMoney" value="0.125" />', '<param name="marginalUtilityOfMoney" value="0.10002" />'),
           ('<param name="marginalUtilityOfTraveling_util_hr" value="-6.88" />', '<param name="marginalUtilityOfTraveling_util_hr" value="-4.443" />'),
           ('<module name="scoring">', '<module name="modeTaste">\n\t\t<param name="car" value="1.507" />\n\t\t<param name="pt" value="1.738" />\n\t\t<param name="bike" value="0.880" />\n\t\t<param name="ride" value="2.861" />\n\t</module>\n\t<module name="scoring">')]


def update(asc, share, target, step=1.0):
    """share, target in % (any scale, normalised here); returns new constants, walk = 0; step > 1 = over-relaxation (A4: one round removed only 30-45% of the error)"""
    ts, ss = sum(target.values()), sum(share.values())
    f = lambda m: math.log((target[m] / ts) / max(share[m] / ss, 1e-4))
    return {m: (0.0 if m == "walk" else asc[m] + step * (f(m) - f("walk"))) for m in asc}


def shares(trips_csv_zst, prefix="dp"):
    import pandas as pd, zstandard
    t = pd.read_csv(io.BytesIO(zstandard.ZstdDecompressor().stream_reader(open(trips_csv_zst, "rb")).read()), sep=";", low_memory=False, usecols=["person", "main_mode"])
    r = t[t.person.astype(str).str.startswith(prefix)]
    vc = r.main_mode.value_counts(normalize=True) * 100
    return {m: float(vc.get(m, 0.0)) for m in START}, len(r)


def write_config(base, asc, out, utility="base", psim=0, ring=None):
    s = open(base, encoding="utf8").read()
    if psim:  # D30: pseudo-simulation, a QSim iteration every `psim` iterations (PSimSetup.java); the module must exist before --config: overrides
        s = s.replace("</config>", f'\t<module name="psim">\n\t\t<param name="iterationsPerCycle" value="{psim}" />\n\t</module>\n</config>')
    if utility == "berlin7":
        for a, b in BERLIN7:
            assert s.count(a) == 1, a
            s = s.replace(a, b)
        s, n = re.subn(r'(<param name="mode" value="bike" /><param name="constant" value="[^"]*" /><param name="marginalUtilityOfTraveling_util_hr" value=")0.0', r"\g<1>-1.309", s)
        assert n == 1
    if ring:  # D36: shifts of the constants for ring residents, MatsimModelImplementation.java
        assert s.count('<module name="modeTaste">') == 1, "ring shifts need --utility berlin7"
        s = s.replace('<module name="modeTaste">', '<module name="modeTaste">' + "".join(f'\n\t\t<param name="ring.{m}" value="{v:.6f}" />' for m, v in ring.items()))
    for m, v in asc.items():
        s, n = re.subn(r'(<param name="mode" value="%s" /><param name="constant" value=")[^"]*(")' % m, r"\g<1>%.6f\2" % v, s)
        assert n == 1, m
    open(out, "w", encoding="utf8").write(s)


def selected_plans(src_zst, dst_gz):
    """selected plan only, no score (warm start)"""
    import zstandard
    from lxml import etree
    n = 0
    with zstandard.ZstdDecompressor().stream_reader(open(src_zst, "rb")) as f, gzip.open(dst_gz, "wb") as o:
        o.write(b'<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE population SYSTEM "http://www.matsim.org/files/dtd/population_v6.dtd">\n<population>\n')
        for _, p in etree.iterparse(f, tag="person"):
            for pl in p.findall("plan"):
                if pl.get("selected") != "yes": p.remove(pl)
                else:
                    pl.attrib.pop("score", None)
            o.write(etree.tostring(p)); n += 1; p.clear()
        o.write(b"</population>\n")
    return n


def selftest():
    assert all(sum(t.values()) == 100 for t in TARGETS.values()), TARGETS
    assert abs(sum(RING.values()) - 100) < 1e-9
    t = TARGETS["S"]; a = dict(START)
    u = update({m: 0.0 for m in START}, t, t); assert all(abs(v) < 1e-9 for v in u.values()), u  # on target: no change
    sh = dict(car=36, ride=28, pt=21, walk=11, bike=4)  # A3 result
    u = update({m: 0.0 for m in START}, sh, t)
    assert u["walk"] == 0 and u["ride"] < u["pt"] < 0 and abs(u["ride"] - (math.log(.11 / .28) - math.log(.18 / .11))) < 1e-9, u
    print("selftest ok", {k: round(v, 3) for k, v in u.items()})


def run(a):
    st = Path(a.state); st.mkdir(parents=True, exist_ok=True)
    tgt = TARGETS[a.target]; sf = st / "asc.json"
    S = json.load(open(sf)) if sf.exists() else dict(asc=dict(START), done=False, round=0)
    hist = st / "history.csv"
    plans = str(st / "plans_next.xml.gz") if (st / "plans_next.xml.gz").exists() else a.plans
    rounds = [None] if a.confirm else range(a.first, a.last + 1)
    for r in rounds:
        if S["done"] and not a.confirm:
            print("targets reached, skip round", r); continue
        tag = f"confirm_s{a.seed}" if a.confirm else f"r{r}"
        cfg = Path(a.config).parent / f"_asc_{a.target}_{tag}.xml"; write_config(a.config, S["asc"], cfg, a.utility, a.psim, S.get("ring"))  # next to the base config (relative inputs)
        out = f"output/asc_{a.target}_{tag}"
        cmd = [a.java, f"-Xmx{a.xmx}", "-Dmatsim.preferLocalDtds=true", "-jar", a.jar, "run", "--config", str(cfg), "--output", out, "--iterations", str(a.iterations),
               f"--config:plans.inputPlansFile={Path(plans).resolve().as_posix()}", f"--config:global.randomSeed={a.seed}",
               f"--config:controller.writeEventsInterval={a.iterations if a.confirm else 0}"] + [f"--config:{x}" for x in a.set]
        print(" ".join(cmd), flush=True)
        # the config sits in state/, so inputs relative to scenarios/lodz_modes are given absolute
        import shutil, time
        for k in range(3):  # retry early crashes only (DTDs come from the jar, ERRORS 22)
            t0 = time.time(); rc = subprocess.run(cmd).returncode
            if rc == 0: break
            if k == 2 or time.time() - t0 > 900: raise SystemExit(f"MATSim failed, exit {rc}")
            shutil.rmtree(out, ignore_errors=True); time.sleep(60)
        shutil.copy(cfg, st / f"config_{tag}.xml")
        sh, n = shares(f"{out}/output_trips.csv.zst")
        err = {m: sh[m] - tgt[m] for m in sh}
        row = dict(tag=tag, trips=n, **{f"asc_{m}": round(v, 4) for m, v in S["asc"].items()}, **{f"share_{m}": round(v, 2) for m, v in sh.items()}, max_abs_err_pp=round(max(abs(v) for v in err.values()), 2))
        print("ring:", {m: round(v, 2) for m, v in shares(f"{out}/output_trips.csv.zst", "dR")[0].items()}, "target", RING, flush=True)
        new = not hist.exists()
        with open(hist, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(row)); new and w.writeheader(); w.writerow(row)
        print(row, flush=True)
        if a.confirm:
            os.system(f"uv run python -I scenarios/lodz_modes/analyze_a3.py {out} scenarios/lodz_modes/transitVehicles.xml.gz {a.sample} {st}/analyze_{tag}.json > /dev/null")
            os.system(f"uv run python -I scenarios/lodz_modes/chain_check.py {out}/output_trips.csv.zst {st}/chain_{tag}.json > /dev/null")
            continue
        if row["max_abs_err_pp"] <= TOL_PP: S["done"] = True
        else: S["asc"] = update(S["asc"], sh, tgt, a.step)
        S["round"] = r; json.dump(S, open(sf, "w"), indent=1)
        print("plans:", selected_plans(f"{out}/output_plans.xml.zst", st / "plans_next.xml.gz"), flush=True)
        plans = str(st / "plans_next.xml.gz")
        for x in Path(out).glob("*.zst"): x.unlink()  # keep the runner disk: only state is an artifact
    json.dump(S, open(sf, "w"), indent=1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest": selftest(); sys.exit()
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--target", default="S2", choices=TARGETS); ap.add_argument("--state", default="state")
    ap.add_argument("--first", type=int, default=1); ap.add_argument("--last", type=int, default=4); ap.add_argument("--step", type=float, default=1.0); ap.add_argument("--utility", default="base", choices=["base", "berlin7"]); ap.add_argument("--iterations", type=int, default=50)
    ap.add_argument("--confirm", action="store_true"); ap.add_argument("--seed", type=int, default=4711); ap.add_argument("--sample", type=float, default=0.1)
    ap.add_argument("--config", default="scenarios/lodz_modes/config_10pct.xml"); ap.add_argument("--plans", default="scenarios/lodz_modes/plans_a3_10pct.xml.gz")
    ap.add_argument("--jar", default="matsim/matsim-example-project-0.0.1-SNAPSHOT.jar"); ap.add_argument("--java", default="java"); ap.add_argument("--xmx", default="13g")
    ap.add_argument("--set", action="append", default=[]); ap.add_argument("--psim", type=int, default=0); run(ap.parse_args())
