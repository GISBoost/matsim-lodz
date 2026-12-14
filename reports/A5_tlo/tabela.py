"""A5: %RMSE (FHWA) and median model/count per run, from walidacja.json of pipeline/walidacja_lodz.py. Runs not present yet are skipped.
usage: uv run python -I reports/A5_tlo/tabela.py > reports/A5_tlo/tabela.md"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
RUNS = [("baza N1, tylko auto", "reports/L8_kalibracja/walidacja_l8p_s%s"), ("tryby S2, stare tło", "reports/A5_tlo/walidacja_S2_stare_tlo_s%s"),
        ("tryby S2, nowe tło", "reports/A5_tlo/walidacja_a5_s%s")]
COLS = [("GPR dopas.", lambda r: r["counts"]["dopasowanie"]["lekkie"]["GPR"]), ("GPR walid.", lambda r: r["counts"]["walidacja"]["lekkie"]["GPR"]),
        ("SMH dopas.", lambda r: r["counts"]["dopasowanie"]["lekkie"]["SMH"]), ("SMH walid.", lambda r: r["counts"]["walidacja"]["lekkie"]["SMH"]),
        ("ciężkie walid.", lambda r: r["counts"]["walidacja"]["ciezkie"]["razem"]), ("tab. 3 (p75)", lambda r: r["tab3"]["p75_przekrojow"]), ("mapa 2018", lambda r: r["mapa2018"]["wszystkie"])]
print("| run | seed | " + " | ".join(c for c, _ in COLS) + " |\n|" + "---|" * (len(COLS) + 2))
for name, pat in RUNS:
    for s in (4711, 1):
        p = Path(pat % s) / "walidacja.json"
        if p.exists():
            r = json.loads(p.read_text(encoding="utf-8"))
            print(f"| {name} | {s} | " + " | ".join(f"{f(r)['pct_rmse_fhwa']:.1f}% ({f(r)['median_ratio']:.2f})".replace(".", ",") for _, f in COLS) + " |")
