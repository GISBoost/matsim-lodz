"""Dopisuje pliki z data/raw do data/manifest.csv (path, url, downloaded_utc, bytes, sha256). Istniejący wiersz tej ścieżki jest zastępowany.

Użycie: uv run python pipeline/manifest_add.py <url_albo_opis> <plik> [<plik> ...]
URL pliku skopiowanego z matsim-kutno: ten sam co w manifeście Kutna (skrypt bierze go sam, gdy podasz "kutno").
"""
import csv
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

M = Path("data/manifest.csv")
KUTNO = Path("../matsim-kutno/data/manifest.csv")
HEAD = ["path", "url", "downloaded_utc", "bytes", "sha256"]
rows = {r["path"]: r for r in csv.DictReader(M.open(encoding="utf-8"))} if M.exists() else {}
kut = {r["path"]: r for r in csv.DictReader(KUTNO.open(encoding="utf-8"))} if KUTNO.exists() else {}
url = sys.argv[1]
for f in sys.argv[2:]:
    p = Path(f).as_posix()
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    if url == "kutno":
        k = kut.get(p)
        if k is None:  # plik z data/raw Kutna bez wpisu w jego manifeście
            rows[p] = dict(path=p, url="kopia z matsim-kutno, bez wpisu w manifeście Kutna", downloaded_utc="", bytes=Path(p).stat().st_size, sha256=h)
            continue
        assert not k.get("sha256") or k["sha256"] == h, f"sha256 różni się od manifestu Kutna: {p}"
        rows[p] = dict(path=p, url=k["url"], downloaded_utc=k["downloaded_utc"] + " (kopia z matsim-kutno)", bytes=Path(p).stat().st_size, sha256=h)
    else:
        rows[p] = dict(path=p, url=url, downloaded_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), bytes=Path(p).stat().st_size, sha256=h)
with M.open("w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, HEAD, lineterminator="\n")
    w.writeheader()
    w.writerows(sorted(rows.values(), key=lambda r: r["path"]))
print(len(sys.argv) - 2, "plików, manifest:", len(rows))
