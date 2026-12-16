"""Daytime demand and signal delay check (2026-12-16), follow-up to the TomTom check (reports/tomtom_lodz).

Question: why the model lacks the 10-14 h congestion plateau seen by TomTom on 8 radial corridors (TomTom index ~1.35, model ~1.10).
  1. demand: vehicle-km per hour inside Lodz by vehicle class; degree of saturation x = flow / capacity on the corridor links per hour;
     residents' home -> work / home -> other departure hours vs GBR Gdansk 2022 (config/departure_home_*_gbr2022.csv).
  2. signals: QSim has no red-phase delay (D11 only lowers capacity to s*g/C). Webster uniform delay per signalised approach on the corridor
     routes, d = 0.5 C (1 - g/C)^2 / (1 - g/C * min(x, 0.95)), added to the model corridor times -> index vs TomTom (aggregate medians only).
     g/C = 0.45 (D11, HCM), cycle C = 90 s ZALOZENIE (variants 60 / 120 s).
Usage: uv run python -I reports/przeglad/dzien_sygnalizacja.py [run_dir ...]   (first run = main; events cached in output/dzien/)
"""
import gzip, io, json, re, sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import osmium
import pandas as pd
import shapely
import zstandard
from lxml import etree
from scipy.spatial import cKDTree

sys.path.insert(0, "pipeline")
from tomtom_lodz import CORR_H, city, graph_times, network, snapper  # noqa: E402

OUT, WORK = Path("reports/przeglad/dzien_sygnalizacja"), Path("output/dzien")
RUNS = sys.argv[1:] or ["output/a1d_asc/run-S2-s4711/asc_S2_confirm_s4711", "output/c4r_c4b/a5-run-s4711/asc_S2_confirm_s4711"]
NAMES = {"a1d_asc": "a1d (stare tło)", "c4r_c4b": "C4b"}
SAMPLE, PCE_H = 0.1, 2.5
CLS = ["dp", "t", "c", "o", "h"]   # residents, light background, commuters in, outbound, heavy (tH/hH folded into t/h)
LABEL = dict(dp="mieszkańcy", t="tło lekkie", c="przyjeżdżający", o="wyjeżdżający", h="ciężkie")
GC, CYCLES = 0.45, (60, 90, 120)


def cls_of(v):
    return "dp" if v.startswith("dp") else v[0] if v[0] in "tcoh" else None


def entries(run, n_links, idx):
    f = WORK / (run.replace("/", "_").replace("\\", "_") + ".npz")
    if f.exists():
        return np.load(f)["e"]
    e = np.zeros((len(CLS), n_links, 30), np.float32)
    pe = re.compile(r'time="([\d.]+)" type="entered link" link="([^"]+)" vehicle="([^"]+)"')
    with zstandard.ZstdDecompressor().stream_reader(open(Path(run) / "output_events.xml.zst", "rb")) as fh:
        for line in io.TextIOWrapper(fh, encoding="utf-8"):
            if "entered link" in line and (m := pe.search(line)) and (c := cls_of(m[3])) and (i := idx.get(m[2])) is not None:
                e[CLS.index(c), i, min(int(float(m[1]) // 3600), 29)] += 1
    WORK.mkdir(parents=True, exist_ok=True); np.savez_compressed(f, e=e)
    return e


def capacity(ids):
    cap = {}
    for _, el in etree.iterparse(gzip.open("scenarios/lodz/network.xml.gz"), events=("end",), tag="link"):
        cap[el.get("id")] = float(el.get("capacity")); el.clear()
    return np.array([cap[i] for i in ids])


class Sig(osmium.SimpleHandler):
    def __init__(self):
        super().__init__(); self.n = {}

    def node(self, n):
        if n.tags.get("highway") == "traffic_signals":
            self.n[str(n.id)] = (n.location.lon, n.location.lat)


def signal_nodes(L, xy, node_ids):
    """Network nodes with OSM traffic signals: same id, else nearest network node within 30 m (as CreateNetwork D27)."""
    from pyproj import Transformer
    h = Sig(); h.apply_file("data/raw/osm/lodzkie-261015.osm.pbf")
    pos = {k: i for i, k in enumerate(node_ids)}
    tr = Transformer.from_crs(4326, 2180, always_xy=True)
    tree = cKDTree(xy)
    out = set()
    for k, (lon, lat) in h.n.items():
        if k in pos:
            out.add(pos[k]); continue
        d, j = tree.query(tr.transform(lon, lat))
        if d <= 30:
            out.add(int(j))
    return out, len(h.n)


def route_links(G, uv, o, d):
    from scipy.sparse.csgraph import dijkstra
    _, pred = dijkstra(G, indices=o, return_predecessors=True)
    out, n = [], d
    while n != o and pred[n] >= 0:
        out.append(uv[(pred[n], n)]); n = pred[n]
    return out[::-1]


def webster(x, C):
    return 0.5 * C * (1 - GC) ** 2 / (1 - GC * np.minimum(x, 0.95))


def main():
    L, xy = network()
    node_ids = []  # same order as network() (file order)
    for _, el in etree.iterparse(gzip.open("scenarios/lodz/network.xml.gz"), events=("end",), tag="node"):
        node_ids.append(el.get("id")); el.clear()
    assert len(node_ids) == len(xy)
    idx = pd.Series(np.arange(len(L)), L.id)
    inc = shapely.contains_xy(city(), xy[L.u, 0], xy[L.u, 1])
    cap = capacity(L.id)
    sig, n_osm = signal_nodes(L, xy, node_ids)
    sig_link = L.v.isin(sig).to_numpy() & ~L.type.str.startswith("motorway").to_numpy()
    rep = dict(sygnalizacja=dict(wezly_osm=n_osm, wezly_sieci=len(sig), wloty_z_sygnalizacja=int(sig_link.sum())))

    # corridor routes (free flow, no motorways), as tomtom_lodz model side
    S = pd.read_csv("reports/tomtom_lodz/sample.csv"); K = S[S.kind == "korytarz"]
    snap = snapper(L, xy, ~L.type.str.startswith("motorway").to_numpy())
    free = L.free_s.to_numpy()
    G, uv = graph_times(L, xy, free)
    routes = [route_links(G, uv, snap(r.ox, r.oy), snap(r.dx, r.dy)) for r in K.itertuples()]
    rep["korytarze"] = dict(n=len(routes), dlugosc_km=[round(L.length.to_numpy()[r].sum() / 1000, 1) for r in routes],
                            sygnalizacje=[int(sig_link[r].sum()) for r in routes])

    tt = json.loads(Path("reports/tomtom_lodz/metrics.json").read_text(encoding="utf-8"))["korytarze"]
    hh = tt["godziny"]
    res = {}
    for run in RUNS:
        name = next((v for k, v in NAMES.items() if k in run), run)
        e = entries(run, len(L), idx) / SAMPLE
        r = res[name] = {}
        # 1a vehicle-km per hour inside Lodz by class
        vkm = (e[:, inc, :] * L.length.to_numpy()[inc][None, :, None]).sum(1) / 1000
        r["vkm_h"] = {c: vkm[i, :24].round(0).tolist() for i, c in enumerate(CLS)}
        tot = vkm[:, :24].sum(0)
        pk = int(tot[6:10].argmax()) + 6
        r["vkm"] = dict(doba=round(float(vkm.sum())), godzina_szczytu=pk, poludnie_10_14_do_szczytu=round(float(tot[10:14].mean() / tot[pk]), 3),
                        udzial_klas_10_14={c: round(float(vkm[i, 10:14].sum() / vkm[:, 10:14].sum()), 3) for i, c in enumerate(CLS)},
                        udzial_klas_szczyt={c: round(float(vkm[i, pk] / vkm[:, pk].sum()), 3) for i, c in enumerate(CLS)})
        # 1b degree of saturation on corridor links (pce: heavy 2.5)
        q = e[[0, 1, 2, 3]].sum(0) + PCE_H * e[4]
        x = q / cap[:, None]
        r["x_korytarze"] = {str(h): dict(mediana=round(float(np.median([np.average(x[rt, h], weights=L.length.to_numpy()[rt]) for rt in routes])), 2),
                                         wloty_sygn_mediana=round(float(np.median(np.concatenate([x[[l for l in rt if sig_link[l]], h] for rt in routes]))), 2),
                                         wloty_sygn_x_gt_0_85=round(float(np.mean(np.concatenate([x[[l for l in rt if sig_link[l]], h] for rt in routes]) > 0.85)), 3))
                             for h in (7, 8, 12, 16, 21)}
        # 2 corridor times with Webster delay; model link times from the tomtom cache when it matches the run, else free flow + x-based nothing
        z = WORK.parent / "tomtom" / ("C4b.npz" if "c4b" in run.lower() else "__none__")
        tz = np.load(z) if z.exists() else None
        if tz is None:
            ts, tn = link_times(run, L, idx)
        else:
            ts, tn = tz["ts"], tz["tn"]
        mean = np.maximum(np.where(tn > 0, ts / np.maximum(tn, 1), free[:, None]), free[:, None])
        base = np.array([[mean[rt, h].sum() for h in hh] for rt in routes])
        r["indeks"] = {"model": np.median(base / base.min(1, keepdims=True), 0).round(3).tolist()}
        for C in CYCLES:
            add = np.array([[webster(x[[l for l in rt if sig_link[l]], h], C).sum() for h in hh] for rt in routes])
            t = base + add
            r["indeks"][f"model+sygn_C{C}"] = np.median(t / t.min(1, keepdims=True), 0).round(3).tolist()
            r[f"przyrost_czasu_C{C}"] = dict(noc_21=round(float(np.median(add[:, -1] / base[:, -1])), 3), poludnie_12=round(float(np.median(add[:, hh.index(12)] / base[:, hh.index(12)])), 3))
    rep["runy"] = res
    # 1c residents' departure hours vs GBR (main run, all modes)
    tr = pd.read_csv(Path(RUNS[0]) / "output_trips.csv.zst", sep=";", usecols=["person", "dep_time", "main_mode", "start_activity_type", "end_activity_type"])
    tr = tr[tr.person.str.startswith("dp")]
    tr["h"] = pd.to_timedelta(tr.dep_time).dt.total_seconds() / 3600
    dep = {}
    for key, sel in {"praca": (tr.start_activity_type == "home") & (tr.end_activity_type == "work"),
                     "inne": (tr.start_activity_type == "home") & ~tr.end_activity_type.isin(["work", "education"])}.items():
        pf = pd.read_csv(f"config/departure_home_{'work' if key == 'praca' else 'inne'}_gbr2022.csv")
        edges = [*pf.from_h, pf.to_h.iloc[-1]]
        m = np.histogram(np.clip(tr.h[sel], edges[0], edges[-1] - 1e-9), bins=edges)[0]; m = m / m.sum()
        g = (pf.share_pct / pf.share_pct.sum()).to_numpy()
        dep[key] = dict(od=pf.from_h.tolist(), model=(100 * m).round(1).tolist(), gbr=(100 * g).round(1).tolist(), tv=round(float(0.5 * np.abs(m - g).sum()), 3))
    rep["wyjazdy_mieszkancow"] = dep
    rep["tomtom_indeks_mediana"] = tt["TomTom"]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "dzien_sygnalizacja.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    chart(rep, hh)
    print(json.dumps({k: v for k, v in rep.items() if k != "runy"}, ensure_ascii=False)[:3000])
    for n, r in res.items():
        print(n, json.dumps({k: v for k, v in r.items() if k != "vkm_h"}, ensure_ascii=False))


def link_times(run, L, idx):
    from tomtom_lodz import link_hours
    return link_hours(run, L)


def chart(rep, hh):
    plt.style.use("dark_background")
    fig, ax = plt.subplots(1, 3, figsize=(17, 5.6))
    name = next(iter(rep["runy"])); r = rep["runy"][name]
    v = np.array([r["vkm_h"][c] for c in CLS]); bot = np.zeros(24)
    for i, c in enumerate(CLS):
        ax[0].bar(range(24), v[i] / 1000, bottom=bot, label=LABEL[c]); bot += v[i] / 1000
    ax[0].set_title(f"{name}: tys. poj.-km/h w Łodzi wg klas", fontsize=10); ax[0].set_xlabel("godzina"); ax[0].legend(fontsize=8)
    ax[1].plot(hh, rep["tomtom_indeks_mediana"], "w-o", lw=2.5, label="TomTom (mediana 8 korytarzy)")
    for n, rr in rep["runy"].items():
        for k, st in (("model", "--"), ("model+sygn_C90", "-")):
            ax[1].plot(hh, rr["indeks"][k], st, label=f"{n}: {'model' if k == 'model' else 'model + Webster C 90 s'}")
    ax[1].set_title("indeks czasu korytarza (czas / minimum dnia)", fontsize=10); ax[1].set_xlabel("godzina"); ax[1].legend(fontsize=7.5)
    d = rep["wyjazdy_mieszkancow"]["inne"]
    w = 0.4; xs = np.arange(len(d["od"]))
    ax[2].bar(xs - w / 2, d["model"], w, label=f"model {name}"); ax[2].bar(xs + w / 2, d["gbr"], w, label="GBR Gdańsk 2022")
    ax[2].set_xticks(xs, [str(h) for h in d["od"]], fontsize=7); ax[2].set_xlabel("godzina wyjazdu (początek klasy)")
    ax[2].set_title(f"wyjazdy dom → cele inne niż praca i szkoła [%], TV = {d['tv']:.2f}", fontsize=10); ax[2].legend(fontsize=8)
    fig.text(0.01, 0.01, "Jak czytać: lewy panel = praca przewozowa pojazdów modelu w granicach Łodzi wg godziny wjazdu na link (×10 za próbkę). Środkowy = mediana z 8 korytarzy "
             "do centrum (trasy 8–9 km): czas o danej godzinie / najkrótszy w dniu; linia ciągła = model + opóźnienie Webstera na wlotach z sygnalizacją OSM (g/C 0,45, cykl 90 s, ZAŁOŻENIE). "
             "Prawy = rozkład godzin wyjazdu mieszkańców z domu do celów innych niż praca i szkoła (wszystkie tryby).\n"
             "Źródła: eventy MATSim, OSM highway=traffic_signals, TomTom Routing (agregat, wariant A), GBR Gdańsk 2022. Skrypt: reports/przeglad/dzien_sygnalizacja.py",
             fontsize=7.5, color="#aaa", wrap=True)
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(OUT / "dzien_sygnalizacja.png", dpi=130)


if __name__ == "__main__":
    main()
