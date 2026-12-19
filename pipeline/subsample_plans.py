"""D30: thin a MATSim plans file to a smaller sample (e.g. 10% -> 1%) for cheap exploration runs.

Keeps each <person> with probability `frac` (fixed seed), all other content untouched; gzip with mtime=0 (reproducible sha256).
The vehicles file can stay as is (unused vehicles are harmless). Run with flow/storage capacity factor = new sample size.
Usage: uv run python -I pipeline/subsample_plans.py <in.xml.gz> <out.xml.gz> <frac> [seed]
"""
import gzip, random, re, sys

src, dst, frac = sys.argv[1], sys.argv[2], float(sys.argv[3])
rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 4711)
txt = gzip.open(src, "rt", encoding="utf-8").read()
parts = re.split(r"(<person\b.*?</person>)", txt, flags=re.S)
kept = n = 0
out = []
for p in parts:
    if p.startswith("<person"):
        n += 1
        if rng.random() < frac:
            kept += 1; out.append(p)
    else:
        out.append(p)
with open(dst, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as g:
    g.write("".join(out).encode("utf-8"))
print(f"{dst}: kept {kept} of {n} persons ({kept / n:.4f})")
