"""Door-to-door speed and length by mode, whole day and 7-9, residents (ids dp*). usage: uv run python -W ignore reports/modele_otwarte/predkosci_trybow.py <output_trips.csv.zst> ..."""
import sys, pandas as pd
for f in sys.argv[1:]:
    t = pd.read_csv(f, sep=";", low_memory=False); t = t[t.person.astype(str).str.startswith("dp")]
    t["h"], t["H"] = (pd.to_timedelta(t[c]).dt.total_seconds() / 3600 for c in ("trav_time", "dep_time")); t["km"] = t.traveled_distance / 1000; pk = t[t.H.between(7, 9)]
    v = lambda g: round(g.km.sum() / g.h.sum(), 1)
    print(f); print(pd.DataFrame({m: dict(udzial=round(100 * len(g) / len(t), 1), km=round(g.km.mean(), 1), kmh=v(g), kmh_7_9=v(pk[pk.main_mode == m]), udzial_pow_20km=round(100 * (g.km > 20).sum() / max((t.km > 20).sum(), 1), 1)) for m, g in t.groupby("main_mode")}).T.to_string())
