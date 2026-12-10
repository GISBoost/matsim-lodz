"""L1: pobranie warstw ArcGIS REST map hałasu Łodzi (mapa.lodz.pl) do data/raw/halas/ jako Esri JSON w natywnym EPSG:2177.

Warstwy (docs/research/mapa_akustyczna_2018.md):
  Akustyczna/33  drogi, dane wejściowe Mapy akustycznej 2018 (4268 odcinków; LD CD LE CE LN CN, prędkości VLD..VCN)
  MapaHalasu/26  punkty pomiarowe dróg SMH 2022 (PKT_NAME = PD1..; liczby są w PDF, tab. 18)
Serwer nie obsługuje paginacji (maks. 1000 rekordów), więc pobieramy listę objectIds i zapytania po 500 id.
Transformacji układu nie robimy tutaj (raz, w kodzie: pipeline/pomiary_lodz.py).
Użycie: uv run python pipeline/halas_pobierz.py
"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://mapa.lodz.pl/3/rest/services/WOSIR"
LAYERS = {"akustyczna2018_drogi": "Akustyczna/MapServer/33", "smh2022_punkty_drogi": "MapaHalasu/MapServer/26"}
OUT = Path("data/raw/halas")


def get(url, **params):
    q = urllib.parse.urlencode({**params, "f": "json"}).encode()  # POST: długa lista objectIds nie mieści się w URL (404)
    with urllib.request.urlopen(url, data=q, timeout=120) as r:
        d = json.load(r)
    if "error" in d:
        raise RuntimeError(d["error"])
    return d


OUT.mkdir(parents=True, exist_ok=True)
for name, path in LAYERS.items():
    url = f"{BASE}/{path}/query"
    ids = sorted(get(url, where="1=1", returnIdsOnly="true")["objectIds"])
    feats, meta = [], None
    for i in range(0, len(ids), 500):
        d = get(url, objectIds=",".join(map(str, ids[i:i + 500])), outFields="*", returnGeometry="true")
        feats += d["features"]
        meta = {k: d[k] for k in ("geometryType", "spatialReference", "fields")}
    assert len(feats) == len(ids), (name, len(feats), len(ids))
    (OUT / f"{name}.json").write_text(json.dumps({**meta, "source": f"{BASE}/{path}", "features": feats}, ensure_ascii=False),
                                      encoding="utf-8")
    print(name, len(feats), meta["spatialReference"])
