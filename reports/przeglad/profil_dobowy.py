"""Time-of-day profile of light traffic: model vs SMH 2022 tab. 18 (measured, day 6-22 / night 22-6) and noise map 2018
(modelled, day 6-18 / evening 18-22 / night 22-6).

Usage: uv run python -W ignore reports/przeglad/profil_dobowy.py <run_output_dir> [<run_output_dir> ...] <out_dir>
Writes profil_dobowy.json and profil_dobowy.png. Light = vehicles whose id starts with neither "h" nor "pt_" (PT runs on pseudo links only).
"""
import io, json, re, sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymupdf
import zstandard

runs, OUT = [Path(a) for a in sys.argv[1:-1]], Path(sys.argv[-1])
OUT.mkdir(parents=True, exist_ok=True)
VAL = Path("scenarios/lodz/validation")

# SMH tab. 18: same parse as pipeline/pomiary_lodz.py
t18 = []
for page in pymupdf.open("data/raw/halas/smh2022_lodz_czesc_opisowa.pdf"):
    for t in page.find_tables().tables:
        rows = t.extract()
        if "Kat 4b" in " ".join(str(c) for r in rows[:3] for c in r if c):
            for r in rows:
                if r[1] and str(r[1]).startswith("PD"):
                    v = [int(str(c).replace(" ", "")) for c in r[2:12]]
                    t18.append(dict(pkt=r[1], day=v[0] + v[3] + v[4], night=v[5] + v[8] + v[9]))
t18 = pd.DataFrame(t18).set_index("pkt")
assert len(t18) == 30

cnt = pd.read_csv(VAL / "liczniki_linki.csv", dtype={"nr": str, "link": str})
smh = cnt[cnt.klasa == "SMH"].groupby("nr").link.apply(list)
m18 = pd.read_csv(VAL / "walidacja_2018.csv", keep_default_na=False)
m18 = m18[(m18.links != "") & m18.in_city.astype(str).eq("True")]
m18_links = {r.oid: r.links.split() for r in m18.itertuples()}
ak = json.loads(Path("data/raw/halas/akustyczna2018_drogi.json").read_text(encoding="utf-8"))["features"]
ak = {f["attributes"]["OBJECTID"]: f["attributes"] for f in ak}
need = set(sum(smh.tolist(), [])) | {l for ls in m18_links.values() for l in ls}

H = np.zeros(24)                       # network-wide light link entries per hour
vol = {}                               # link -> 24 hourly light counts (only links we need)
pat = re.compile(r'time="([\d.]+)" type="entered link" link="([^"]+)" vehicle="([^"]+)"')
for d in runs:
    with zstandard.ZstdDecompressor().stream_reader(open(d / "output_events.xml.zst", "rb")) as f:
        for line in io.TextIOWrapper(f, encoding="utf-8"):
            if (m := pat.search(line)) and not m[3].startswith(("h", "pt_")):
                h = int(float(m[1]) // 3600) % 24
                H[h] += 1
                if m[2] in need:
                    vol.setdefault(m[2], np.zeros(24))[h] += 1
Z = np.zeros(24)
prof = lambda ls: sum((vol.get(l, Z) for l in ls), Z.copy())
night = lambda p: p[[22, 23, 0, 1, 2, 3, 4, 5]].sum() / p.sum()

rows = []
for pkt, ls in smh.items():
    p = prof(ls)
    if p.sum() > 0:
        rows.append(dict(pkt=pkt, obs_night=t18.night[pkt] / (t18.day[pkt] + t18.night[pkt]), model_night=night(p), model_veh=p.sum()))
s = pd.DataFrame(rows)
mr = []
for oid, ls in m18_links.items():
    a, p = ak.get(oid), prof(ls)
    if a and p.sum() > 0 and a["LD"] > 0:
        tot = 12 * a["LD"] + 4 * a["LE"] + 8 * a["LN"]
        mr.append(dict(oid=oid, obs_day=12 * a["LD"] / tot, obs_eve=4 * a["LE"] / tot, obs_night=8 * a["LN"] / tot,
                       model_day=p[6:18].sum() / p.sum(), model_eve=p[18:22].sum() / p.sum(), model_night=night(p)))
m = pd.DataFrame(mr)

q = lambda x: [round(float(v), 3) for v in np.percentile(x, [25, 50, 75])]
rep = {"runs": [str(r) for r in runs],
       "smh_tab18_n": len(s), "smh_night_share_obs_p25_50_75": q(s.obs_night), "smh_night_share_model_p25_50_75": q(s.model_night),
       "smh_points": s.round(3).to_dict("records"),
       "map2018_n": len(m),
       **{f"map2018_{k}_share_{w}_p25_50_75": q(m[f"{w}_{k}"]) for k in ("day", "eve", "night") for w in ("obs", "model")},
       "network_light_entries_share_by_hour": (H / H.sum()).round(4).tolist()}
(OUT / "profil_dobowy.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: v for k, v in rep.items() if k != "smh_points"}, indent=1))

plt.style.use("dark_background")
fig, ax = plt.subplots(1, 2, figsize=(13, 5.6))
ax[0].bar(range(24), H / H.sum() * 100, color="#4fa3e0")
ax[0].set(xlabel="godzina wjazdu na link", ylabel="% dobowych wjazdów lekkich", title="Model: profil godzinowy (cała sieć)")
lab = ["dzień 6-18", "wieczór 18-22", "noc 22-6"]
o = [m[f"obs_{k}"].median() * 100 for k in ("day", "eve", "night")]
mo = [m[f"model_{k}"].median() * 100 for k in ("day", "eve", "night")]
x = np.arange(3)
ax[1].bar(x - 0.3, o, 0.3, color="#e0a040", label=f"mapa 2018 (n={len(m)})")
ax[1].bar(x, mo, 0.3, color="#4fa3e0", label="model, te same odcinki")
ax[1].bar(2.3, s.obs_night.median() * 100, 0.3, color="#60c060", label=f"SMH 2022 pomiar (n={len(s)})")
ax[1].bar(2.6, s.model_night.median() * 100, 0.3, color="#2060a0", label="model, punkty SMH")
ax[1].set_xticks(x, lab)
ax[1].set(ylabel="% doby (mediana odcinków)", title="Udział pór doby, ruch lekki")
ax[1].legend(fontsize=8)
for i, v in enumerate(o + mo):
    ax[1].text((i % 3) - 0.3 + 0.3 * (i // 3), v + 0.5, f"{v:.1f}", ha="center", fontsize=8)
fig.text(0.01, 0.01, "Jak czytać: lewy panel = udział wjazdów aut lekkich na linki w każdej godzinie (seedy sumowane, godziny po 24 zawinięte). "
         "Prawy = mediana udziału pór doby na odcinkach: pomarańczowe mapa akustyczna 2018 (dane modelu hałasu, LD·12 + LE·4 + LN·8), "
         "zielone pomiar SMH 2022 tab. 18 (noc 22-6), niebieskie model.\nŹródło: eventy runu, reports/przeglad/profil_dobowy.py",
         fontsize=7.5, wrap=True)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(OUT / "profil_dobowy.png", dpi=130)
