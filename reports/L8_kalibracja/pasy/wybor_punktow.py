"""Wybór miejsc do kontroli pasów na ortofoto: dla ulic o największym błędzie (|model - mapa 2018|, motorway/trunk/primary) środek najdłuższego
odcinka między skrzyżowaniami i wlot skrzyżowania z największą liczbą pasów. Wynik: punkty.csv."""
import pandas as pd
D = "reports/L8_kalibracja/pasy/"
p = pd.read_csv(D + "przekroje.csv"); L = pd.read_csv(D + "linki.csv", low_memory=False).set_index("link")
p = p[p.kl.isin(["motorway", "trunk", "primary"]) & p.ulica.notna()]
r = p.groupby(["kl", "ulica"]).agg(e2=("e2", "sum"), n=("m", "size"), m=("m", "sum"), o=("sdr", "sum")); r["ratio"] = r.m / r.o; r["udz"] = r.e2 / r.e2.sum()
r = r.sort_values("e2", ascending=False); print(r.drop(columns=["m", "o"]).head(22).round(3).to_string())
out = []
for (kl, u), _ in r.head(16).iterrows():
    q = p[(p.ulica == u) & (p.kl == kl)].copy(); q["dl"] = q.main.map(L.dl); q["p_max"] = q.main.map(L.pasy)
    for typ, k in (("odcinek", q.sort_values("dl").iloc[-1]), ("najwiekszy_blad", q.sort_values("e2").iloc[-1])):
        out.append(dict(id=len(out) + 1, ulica=u, typ=typ, x=k.x, y=k.y, pomiar=k.sdr, model=round(k.m), pasy_model=k.pasy_model, links=k.links))
pd.DataFrame(out).to_csv(D + "punkty.csv", index=False, lineterminator="\n"); print(pd.DataFrame(out).drop(columns="links").to_string())
