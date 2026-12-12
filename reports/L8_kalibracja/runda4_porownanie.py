"""L8 runda 4: tabela porównawcza walidacji. Użycie (z katalogu repo, PYTHONIOENCODING=utf-8):
  uv run python -W ignore reports/L8_kalibracja/runda4_porownanie.py <out_prefix> <etykieta>=<katalog_liczników>[+<katalog_reszty>] ...
Katalog walidacji ma walidacja.json (liczniki, tab. 3, mapa 2018), diag_klasy.json, queues.json, check.json, screenlines/screenlines.json.
Gdy podano dwa katalogi, liczniki i tab. 3 pochodzą z pierwszego (nowe przypięcie), reszta z drugiego (nie zależy od przypięcia liczników).
Wyjście: <out_prefix>.json i .md (wiersze = metryki, kolumny = etykiety)."""
import json
import sys
from pathlib import Path

R = Path("reports/L8_kalibracja")


def load(d, f):
    return json.loads((R / d / f).read_text(encoding="utf-8"))


def metrics(c_dir, o_dir):
    w, dk, q, ck = load(c_dir, "walidacja.json"), load(o_dir, "diag_klasy.json"), load(o_dir, "queues.json"), load(o_dir, "check.json")
    sl = load(o_dir, "screenlines/screenlines.json")["runs"]
    sl = next(iter(sl.values()))
    cw, cd = w["counts"]["walidacja"], w["counts"]["dopasowanie"]
    m = {
        "GPR walidacja, lekkie %RMSE (n=31)": cw["lekkie"]["GPR"]["pct_rmse_fhwa"],
        "SMH walidacja, lekkie %RMSE (n=10)": cw["lekkie"]["SMH"]["pct_rmse_fhwa"],
        "walidacja ciężkie %RMSE (n=41)": cw["ciezkie"]["razem"]["pct_rmse_fhwa"],
        "liczniki dopasowania, lekkie %RMSE (n=83)": cd["lekkie"]["razem"]["pct_rmse_fhwa"],
        "tab. 3, mediana przekrojów %RMSE": w["tab3"]["mediana_przekrojow"]["pct_rmse_fhwa"],
        "tab. 3, p75 przekrojów %RMSE": w["tab3"]["p75_przekrojow"]["pct_rmse_fhwa"],
        "tab. 3, p75: mediana model/tab. 3": w["tab3"]["p75_przekrojow"]["median_ratio"],
        "mapa 2018 %RMSE (n=2910)": w["mapa2018"]["wszystkie"]["pct_rmse_fhwa"],
        "mapa 2018 mediana model/pomiar": w["mapa2018"]["wszystkie"]["median_ratio"],
    }
    for k in ("primary", "secondary", "tertiary"):
        m[f"klasa {k}: suma model/pomiar"] = dk["wg_klasy"][k]["sum_model_vs_sum_pomiar"]
    for k, v in sl["lines"].items():
        m[f"screenline {k.split('|')[0]}: model − pomiar [%]"] = v["err_pct"]
    m["screenlines: średni błąd bezwzględny [%]"] = sl["mean_abs_err_pct"]
    m["opóźnienie 6–9 h: udział czasu jazdy [%]"] = round(100 * q["time_share_in_delay"], 1)
    m["przejazdy z opóźnieniem > 60 s [%]"] = round(100 * q["share_traversals_delay_gt60s"], 1)
    m["linki przepełnione > 2× (próbka)"] = q["overfilled_links_gt2x"]
    m["stuck"] = ck["stuck"]
    m["agenci (osoby z wyjazdem)"] = ck["persons_departing"]
    return m


if __name__ == "__main__":
    out, cols = sys.argv[1], {}
    for a in sys.argv[2:]:
        lab, dirs = a.split("=", 1)
        c, o = (dirs.split("+") + [dirs.split("+")[0]])[:2]
        cols[lab] = metrics(c, o)
    Path(out + ".json").write_text(json.dumps(cols, indent=1, ensure_ascii=False), encoding="utf-8")
    keys = list(next(iter(cols.values())))
    md = ["| metryka | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    md += [f"| {k} | " + " | ".join(str(cols[c][k]) for c in cols) + " |" for k in keys]
    Path(out + ".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
