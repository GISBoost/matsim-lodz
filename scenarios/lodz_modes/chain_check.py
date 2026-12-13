"""A3: car and bike return home. Per person (output_trips.csv.zst, trips in order): the vehicle of a chain mode starts at home
(start of the first trip) and every car/bike trip must start where the previous car/bike trip of that mode ended; the last must end at home.
usage: chain_check.py output_trips.csv.zst [out.json]"""
import io, json, sys
import pandas as pd, zstandard
t = pd.read_csv(io.BytesIO(zstandard.ZstdDecompressor().stream_reader(open(sys.argv[1], 'rb')).read()), sep=';', low_memory=False)
t = t[t.person.astype(str).str.startswith('dp')].sort_values(['person', 'trip_number'])
key = lambda x, y: (round(x), round(y))
res = {'persons': 0}; bad = {'car': 0, 'bike': 0}; used = {'car': 0, 'bike': 0}
for p, g in t.groupby('person', sort=False):
    res['persons'] += 1
    home = key(g.start_x.iloc[0], g.start_y.iloc[0])
    for m in ('car', 'bike'):
        loc = home; ok = True; any_ = False
        for r in g.itertuples():
            if r.main_mode == m:
                any_ = True
                if key(r.start_x, r.start_y) != loc: ok = False
                loc = key(r.end_x, r.end_y)
        if any_:
            used[m] += 1
            if not ok or loc != home: bad[m] += 1
res.update(persons_using=used, persons_chain_broken=bad)
print(json.dumps(res))
if len(sys.argv) > 2: json.dump(res, open(sys.argv[2], 'w'))
