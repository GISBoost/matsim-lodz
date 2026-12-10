"""L1: BDL (bez klucza) dla gm. Łódź (jednostka BDL 051011661011, TERYT 1061011).

Wyjścia (data/raw, wpisy w data/manifest.csv):
  data/raw/g2/bdl_lodz.json: P4507 (pracujący wg miejsca zamieszkania) i P4508 (wg siedziby pracy) 2023-2025, zmienne jak w Kutnie.
  data/raw/g_atrybuty/bdl_P4181_nsp2021_lodz.csv: P4181 NSP 2021 (wiek pojedynczymi rocznikami × płeć) dla Łodzi (unit = Lodz)
  plus wiersze Lodzkie i Polska skopiowane z pliku Kutna (bdl_P4181_nsp2021.csv, ten sam URL i rok).
Użycie: uv run python pipeline/bdl_lodz.py
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

B = "https://bdl.stat.gov.pl/api/v1/"
U = "051011661011"
RAW = Path("data/raw")


def get(path, **kw):
    kw.update(format="json", lang="pl")
    for attempt in range(8):  # BDL bez klucza: limit zapytań (429), czekamy i ponawiamy
        try:
            with urllib.request.urlopen(B + path + "?" + urllib.parse.urlencode(kw, doseq=True), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(15 * (attempt + 1))
    raise RuntimeError("BDL 429 po 8 próbach")


VARS = {"P4508 ogółem (siedziba pracy głównej)": 1735396, "P4508 mężczyźni": 1735397, "P4508 kobiety": 1735398,
        "P4507 ogółem wg miejsca zamieszkania": 1735394, "P4507 w podmiotach ≤5 pracujących": 1735395}
out = {}
for k, v in ({} if (RAW / "g2/bdl_lodz.json").exists() else VARS).items():  # już pobrane: pomijamy (limit 429)
    d = get(f"data/by-unit/{U}", **{"var-id": v, "year": [2023, 2024, 2025]})
    out[k] = [{x["id"]: [(y["year"], y["val"]) for y in x["values"]]} for x in d["results"]]
    print(k, out[k])
(RAW / "g2").mkdir(parents=True, exist_ok=True)
if out:
    (RAW / "g2/bdl_lodz.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

# P4181: lista zmiennych z pliku Kutna (bdl_P4181_variables.json, ta sama odpowiedź API); n1 = płeć, n2 = wiek
vars_ = {v["id"]: v for v in json.loads((RAW / "g_atrybuty/bdl_P4181_variables.json").read_text(encoding="utf-8"))}
SEXMAP = {"ogółem": "T", "mężczyźni": "M", "kobiety": "K"}
rows = []
ids = list(vars_)
for i in range(0, len(ids), 20):  # małe paczki z przerwą: limit zapytań BDL bez klucza
    d = get(f"data/by-unit/{U}", **{"var-id": ids[i:i + 20], "year": 2021, "page-size": 100})
    for x in d["results"]:
        v = vars_[x["id"]]
        rows.append(dict(unit="Lodz", sex=SEXMAP[v["n1"]], age=v["n2"], pop=x["values"][0]["val"]))
    time.sleep(3)
lodz = pd.DataFrame(rows)
kut = pd.read_csv(RAW / "g_atrybuty/bdl_P4181_nsp2021.csv", dtype={"age": str})
assert set(lodz.age) == set(kut.age), sorted(set(lodz.age) ^ set(kut.age))[:10]
assert len(lodz) == len(vars_), (len(lodz), len(vars_))  # domyślny page-size BDL = 10 obcinał wyniki
res = pd.concat([lodz, kut[kut.unit != "Kutno"]], ignore_index=True)
res.to_csv(RAW / "g_atrybuty/bdl_P4181_nsp2021_lodz.csv", index=False, lineterminator="\n")
t = lodz[(lodz.sex == "T") & (lodz.age == "ogółem")]["pop"]
print("P4181 Łódź ogółem:", t.tolist(), "wierszy:", len(lodz))
