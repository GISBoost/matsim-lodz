"""A1b: BDL (bez klucza) dla gm. Łódź: ludność wg 5-letnich grup wieku (P2137, 2025) oraz uczniowie i studenci (liczby do plików planów dnia).
Wyjście: data/raw/g_atrybuty/bdl_a1b_lodz.json (zmienna -> {rok: wartość}); wpis do data/manifest.csv robi pipeline/manifest_add.py.
Użycie: uv run python pipeline/bdl_a1b.py"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, "pipeline")
import urllib.error, urllib.parse, urllib.request

B, U = "https://bdl.stat.gov.pl/api/v1/", "051011661011"
OUT = Path("data/raw/g_atrybuty/bdl_a1b_lodz.json")


def get(path, **kw):
    kw.update(format="json", lang="pl")
    for a in range(8):
        try:
            with urllib.request.urlopen(B + path + "?" + urllib.parse.urlencode(kw, doseq=True), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(15 * (a + 1))
    raise RuntimeError("BDL 429")


AGE = {"5-9": 72307, "10-14": 72308, "15-19": 72309, "20-24": 47734, "25-29": 47694, "30-34": 47722, "35-39": 47701, "40-44": 47707, "45-49": 47726,
       "50-54": 47717, "55-59": 47732, "60-64": 47739, "65-69": 72239, "70-74": 76022, "75-79": 76023, "80-84": 76024, "85+": 76025, "ogółem": 72305}
OTHER = {"P3485 uczniowie szkół ponadpodstawowych bez policealnych": 455431, "P2031 uczniowie liceów ogólnokształcących dla dorosłych": 1157,
         "P4622 uczniowie szkół ponadpodstawowych przyjeżdżający": 1752295, "P4622 uczniowie szkół ponadpodstawowych wyjeżdżający": 1752294,
         "P4621 uczniowie szkół podstawowych przyjeżdżający": 1752289, "P4621 uczniowie szkół podstawowych wyjeżdżający": 1752288,
         "P3226 studenci": 377822}
out = {"jednostka": U, "wiek_P2137": {}, "inne": {}}
for name, v in {**{f"P2137 {k}": x for k, x in AGE.items()}, **OTHER}.items():
    d = get(f"data/by-unit/{U}", **{"var-id": v, "year": [2023, 2024, 2025]})
    vals = {str(y["year"]): y["val"] for r in d["results"] for y in r["values"]}
    (out["wiek_P2137"] if name.startswith("P2137") else out["inne"])[name] = dict(var=v, wartosci=vals)
    print(name, vals)
    time.sleep(1)
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
