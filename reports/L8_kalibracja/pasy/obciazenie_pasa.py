"""L8 (pasy): obciążenie pasa w szczycie (mapa 2018, połowa FIT) i w modelu wg przekroju i prędkości; podstawa przepustowości wg liczby pasów.
Szczyt = (LD+CD) średnia 6-18 x 1,124 (profil D7, jak diag_przepustowosc.py), podział kierunków 50/50 (ZAŁOŻENIE, zaniża szczyt kierunkowy)."""
import json
from pathlib import Path
import numpy as np, pandas as pd
D = "reports/L8_kalibracja/pasy/"; q = pd.read_csv(D + "przekroje_osmgeom.csv", dtype={"oid": str}); L = pd.read_csv(D + "linki.csv", low_memory=False).set_index("link")
part = pd.read_csv("scenarios/lodz/validation/split_2018.csv", dtype=str).set_index("oid").part; q["part"] = q.oid.map(part)
a = pd.DataFrame([f["attributes"] for f in json.loads(Path("data/raw/halas/akustyczna2018_drogi.json").read_text(encoding="utf-8"))["features"]])
k = float((a.LD + a.CD).sum() / (12 * (a.LD + a.CD) + 4 * (a.LE + a.CE) + 8 * (a.LN + a.CN)).sum()) * 1.124; print("udział szczytu w dobie:", round(k, 4))
ls = q.links.str.split(); q["pasy"] = ls.map(lambda s: sum(L.pasy[l] for l in s)); q["v"] = ls.map(lambda s: np.mean([L.v[l] for l in s])); q["bus"] = ls.map(lambda s: any(L.bus[l] for l in s))
q["dl"] = ls.map(lambda s: min(L.dl[l] for l in s)); q = q[q.ppd.notna() & q.kl.isin(["primary", "secondary", "tertiary"])]
q["o_h"], q["m_h"] = q.sdr * k / q.pasy, q.m * k / q.pasy
def f(g): return pd.Series({"n": len(g), "ulic": g.ulica.nunique(), "pomiar_p50": g.o_h.median(), "pomiar_p90": g.o_h.quantile(.9), "pomiar_p95": g.o_h.quantile(.95), "model_p50": g.m_h.median(), "model_p95": g.m_h.quantile(.95), "v_model": g.v.mean(), "iloraz": g.m.sum() / g.sdr.sum(), "pct_rmse": np.sqrt(((g.m - g.sdr) ** 2).mean()) / g.sdr.mean() * 100})
F = q[q.part == "fit"]; P = q.ppd.map({"1/2": 1, "2/1": 1, "2/2": 2, "2/3": 3}).fillna(4); q["pk"] = P
for lab, g in (("FIT", q[q.part == "fit"]), ("TEST", q[q.part == "test"])): print(lab); print(g.groupby("pk").apply(f).round(2).to_string())
print(q[q.part == "fit"].groupby(["kl", "pk"]).apply(f).round(2).to_string())
print("wg prędkości w modelu (całość):"); print(q.groupby(["pk", pd.cut(q.v, [0, 35, 45, 55, 100])], observed=True).apply(f)[["n", "iloraz", "pct_rmse", "o" if 0 else "pomiar_p50"]].round(2).to_string())
q[q.part == "fit"].groupby("pk").apply(f).round(2).to_csv(D + "obciazenie_pasa.csv", lineterminator="\n")
