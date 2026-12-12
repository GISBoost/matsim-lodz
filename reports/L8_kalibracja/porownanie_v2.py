"""L8 runda 3: mapa 2018, przypięcie v1 (walidacja_2018_v1.csv) i v2 (walidacja_2018.csv) na tych samych natężeniach linków.
Użycie: uv run python -W ignore reports/L8_kalibracja/porownanie_v2.py <out.json> <etykieta>=<katalog_runu> ..."""
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import zstandard
from lxml import etree

VAL = Path("scenarios/lodz/validation")
PAT = re.compile(r'type="entered link" link="([^"]+)"')


def volumes(run):
    v = {}
    with zstandard.ZstdDecompressor().stream_reader(open(Path(run) / "output_events.xml.zst", "rb")) as f:
        for line in io.TextIOWrapper(f, encoding="utf-8"):
            if m := PAT.search(line):
                v[m[1]] = v.get(m[1], 0) + 1
    s = float(etree.parse(str(Path(run) / "output_config.xml")).find(".//module[@name='qsim']/param[@name='flowCapacityFactor']").get("value"))
    return {k: x / s for k, x in v.items()}  # próbka -> 100% (audyt L8 r.4: było na sztywno x10)


def stat(m, o):
    a, b = np.polyfit(m, o, 1)
    return dict(n=len(o), pct_rmse=round(float(np.sqrt(((m - o) ** 2).mean()) / o.mean() * 100), 1),
                mape=round(float((abs(m - o) / o).mean() * 100), 1), suma=round(float(m.sum() / o.sum()), 3),
                mediana=round(float((m / o).median()), 2), r2=round(float(np.corrcoef(m, o)[0, 1] ** 2), 2))


if __name__ == "__main__":
    V = {k: pd.read_csv(VAL / f, dtype={"oid": str}, keep_default_na=False) for k, f in (("v1", "walidacja_2018_v1.csv"), ("v2", "walidacja_2018.csv"))}
    V = {k: d[(d.links != "") & (d.in_city.astype(str) == "True") & (d.sdr > 0)] for k, d in V.items()}
    rep = {}
    for arg in sys.argv[2:]:
        lab, run = arg.split("=", 1)
        vol = volumes(run)
        rep[lab] = {k: stat(d.links.map(lambda s: sum(vol.get(x, 0) for x in s.split())), d.sdr) for k, d in V.items()}
        print(lab, rep[lab], flush=True)
    Path(sys.argv[1]).write_text(json.dumps(rep, indent=1), encoding="utf-8")
