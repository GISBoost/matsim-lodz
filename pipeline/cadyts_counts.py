"""M3 (L8): MATSim counts file for Cadyts from the FIT count sections only (GPR 2025 + SMH 2022, fit=True).

Usage: uv run python pipeline/cadyts_counts.py <out_counts.xml>
Per link: daily target = light x direction share and heavy x direction share (same rule as walidacja_lodz.py), split into
hours with config/hourly_profile_lisica2025.csv (light_pct / heavy_pct; ZAŁOŻENIE D7, the Lisica profile is not Lodz).
Volumes are written at FULL scale (100%). MATSim 2026.0 (checked in the sources): Cadyts SimResultsContainerImpl and
CountsComparisonAlgorithm both MULTIPLY simulated volumes by counts.countsScaleFactor, while GlobalConfigGroup.checkConsistency
demands countsScaleFactor == flowCapacityFactor (0.1), which would compare 1% of traffic with 100% counts. So the Cadyts
config uses the classic countsScaleFactor = 1 / sample (10) and MatsimModelImplementation relaxes that one check for
Cadyts runs only. Full-scale counts also keep Cadyts' measurement variance (minFlowStddev 25 veh/h) meaningful.
Validation sections (fit=False), the 2018 map and SMH tab. 3 are not written, so they stay independent.
"""
import sys

import pandas as pd

LIGHT = ["osobowe_dr", "mikrobusy_dr", "motocykle_dr", "lekkie_ciez_dr"]
HEAVY = ["ciez_bez_przycz_dr", "ciez_z_przycz_dr", "autobusy_dr", "ciagniki_dr"]
out = sys.argv[1]
c = pd.read_csv("scenarios/lodz/validation/liczniki_linki.csv", dtype={"link": str, "nr": str})
c = c[c.fit]
c["l"], c["h"] = c[LIGHT].sum(axis=1) * c.udzial_kier, c[HEAVY].sum(axis=1) * c.udzial_kier
per = c.groupby("link").agg(nr=("nr", "first"), l=("l", "sum"), h=("h", "sum"))
prof = pd.read_csv("config/hourly_profile_lisica2025.csv").sort_values("hour_from")
lp, hp = prof.light_pct / prof.light_pct.sum(), prof.heavy_pct / prof.heavy_pct.sum()
rows = ['<?xml version="1.0" encoding="UTF-8"?>',
        '<counts xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://matsim.org/files/dtd/counts_v1.xsd"'
        ' name="lodz_fit" desc="GPR2025+SMH2022 fit sections, full scale" year="2025">']
for link, r in per.iterrows():
    rows.append(f'\t<count loc_id="{link}" cs_id="{r.nr}">')
    for h in range(24):
        rows.append(f'\t\t<volume h="{h + 1}" val="{r.l * lp.iloc[h] + r.h * hp.iloc[h]:.3f}"/>')
    rows.append("\t</count>")
rows.append("</counts>")
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
print(f"links: {len(per)}, sections: {per.nr.nunique()}, daily sum: {(per.l + per.h).sum():.0f}")
