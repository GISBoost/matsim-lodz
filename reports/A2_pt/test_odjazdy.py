"""A2 test: liczba odjazdów każdej linii w transitSchedule = liczba kursów w GTFS w dniu modelu (ZDiT i kolej).
usage: uv run python -I reports/A2_pt/test_odjazdy.py <transitSchedule.xml.gz> <zdit.zip> <rail_cut.zip>"""
import gzip, io, sys, zipfile, collections
import pandas as pd
from lxml import etree

sched, zdit, rail = sys.argv[1:4]
DAY = "20261208"
def gtfs_counts(zp, prefix):
    z = zipfile.ZipFile(zp); rd = lambda n: pd.read_csv(z.open(n), dtype=str, keep_default_na=False)
    cd, tr = rd("calendar_dates.txt"), rd("trips.txt")
    on = set(cd.service_id[(cd.date == DAY) & (cd.exception_type == "1")]) - set(cd.service_id[(cd.date == DAY) & (cd.exception_type == "2")])
    t = tr[tr.service_id.isin(on)]
    return collections.Counter(prefix + r for r in t.route_id)
exp = gtfs_counts(zdit, "zdit_") + gtfs_counts(rail, "rail_")
got = collections.Counter()
with gzip.open(sched, "rb") as f:
    for _, el in etree.iterparse(f, tag="transitLine"):
        lid = el.get("id"); got[lid[:5] + lid.split("---", 1)[1]] += len(el.findall(".//departure"))
        el.clear()
# line id = prefix + route_short_name + "---" + route_id
bad = {k: (exp.get(k, 0), got.get(k, 0)) for k in set(exp) | set(got) if exp.get(k, 0) != got.get(k, 0)}
print("lines GTFS:", len(exp), " lines schedule:", len(got), " departures GTFS:", sum(exp.values()), " schedule:", sum(got.values()))
print("lines with different counts:", len(bad)); [print(" ", k, v) for k, v in sorted(bad.items())[:20]]
print("per feed:", {p: (sum(v for k, v in exp.items() if k.startswith(p)), sum(v for k, v in got.items() if k.startswith(p))) for p in ("zdit_", "rail_")})
sys.exit(1 if bad else 0)
