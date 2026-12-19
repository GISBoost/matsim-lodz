"""D33: compare runs on GPR counters, fit vs validation, light and heavy, with Berlin/Swiss-style metrics (R², SQV10k, OLS slope, GEH<5).
Also validation without counters used as border-zone weights (border_zones.csv gpr_val). Usage: uv run python pipeline/d33_cmp.py <walidacja_dir> ...
Targets (validation counters): Open Berlin daily R² 0,91 / SQV10k 0,78 / slope 0,95 (lit_kalibracja_matsim.md 3.7), Swiss GEH<=5 84% (Dib, Balac 2026)."""
import sys
import numpy as np
import pandas as pd

leak = set(pd.read_csv("scenarios/lodz/demand/border_zones.csv", dtype={"gpr_nr": str}).query("gpr_val").gpr_nr)


def metrics(o, m):
    rmse = np.sqrt(((m - o) ** 2).mean())
    geh = np.sqrt(2 * (m - o) ** 2 / (m + o)) / np.sqrt(24)   # daily GEH / sqrt(24), as walidacja_lodz.py
    sqv = 1 / (1 + np.sqrt((m - o) ** 2 / (10000 * o)))       # SQV with f = 10 000 (daily), Friedrich et al.
    b = np.polyfit(m, o, 1)[0] if len(o) > 2 else np.nan       # model on X, count on Y
    r2 = np.corrcoef(m, o)[0, 1] ** 2
    return dict(n=len(o), pct_rmse=100 * rmse / o.mean(), ratio=m.sum() / o.sum(), r2=r2, slope=b, sqv10k=sqv.mean(), geh5=(geh < 5).mean())


rows = []
for d in sys.argv[1:]:
    c = pd.read_csv(f"{d}/liczniki_model.csv", dtype={"nr": str})
    c = c[c.src == "GPR"]
    for cls, oc, mc in (("lekkie", "obs_l", "mod_l"), ("ciezkie", "obs_h", "mod_h")):
        for name, s in (("dopasowanie", c[c.fit]), ("walidacja", c[~c.fit]), ("walid_bez_wag", c[~c.fit & ~c.nr.isin(leak)])):
            rows.append(dict(run=d.rstrip("/").split("/")[-1], cls=cls, set=name, **metrics(s[oc].to_numpy(float), s[mc].to_numpy(float))))
t = pd.DataFrame(rows)
pd.set_option("display.width", 220)
print(t.round(3).to_string(index=False))
