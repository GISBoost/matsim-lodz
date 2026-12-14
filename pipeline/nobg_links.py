"""A5: car volumes WITHOUT background (t...) and heavy (h...) agents from the events of a run that had them, in the layout read by
background_od.py (<out>/output_links.csv.zst with link;vol_car and <out>/output_config.xml with flowCapacityFactor). No second MATSim run needed.
Counting as in MATSim vol_car (checked with --check against a run without background): 'left link' + the link where the trip ends is not counted.
  uv run python -I pipeline/nobg_links.py <events.xml.zst> <flowCapacityFactor> <out_dir>
  uv run python -I pipeline/nobg_links.py --check <model_output_dir without background>"""
import io, re, sys
from collections import Counter
from pathlib import Path
import pandas as pd, zstandard

LEFT = re.compile(r'type="left link" link="([^"]+)" vehicle="([^"]+)"')


def volumes(events):
    """vehicles per link and class (first letters of the id); hex zones give ids like tH30_..., so the class is the first letter; p = public transport"""
    vol, kinds = Counter(), Counter()
    with zstandard.ZstdDecompressor().stream_reader(open(events, "rb")) as f:
        for line in io.TextIOWrapper(f, encoding="utf-8"):
            m = LEFT.search(line)
            if not m:
                continue
            k = re.match(r"[a-zA-Z]*", m[2])[0]
            kinds[k] += 1
            if k[:1] not in ("t", "h", "p") and not m[1].startswith("pt_"):
                vol[m[1]] += 1
    return vol, kinds


if sys.argv[1] == "--check":
    d = Path(sys.argv[2])
    ref = pd.read_csv(d / "output_links.csv.zst", sep=";", dtype={"link": str}).set_index("link").vol_car
    v, kinds = volumes(d / "output_events.xml.zst")
    own = ref.index.map(lambda l: v.get(l, 0))
    print(dict(kinds), "links:", len(ref), "different:", int((own != ref).sum()), "sum:", int(sum(own)), int(ref.sum()))
    sys.exit(int((own != ref).any()))
out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
v, kinds = volumes(sys.argv[1])
pd.DataFrame(sorted(v.items()), columns=["link", "vol_car"]).to_csv(out / "output_links.csv.zst", sep=";", index=False)
(out / "output_config.xml").write_text(f'<config><module name="qsim"><param name="flowCapacityFactor" value="{float(sys.argv[2])}"/></module></config>', encoding="utf-8")
print(dict(kinds), "links with traffic:", len(v), "sum:", sum(v.values()))
