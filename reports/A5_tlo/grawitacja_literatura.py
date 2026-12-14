"""Literature check (docs/research/lit_odleglosci.md): home-X distances in the A1b plans vs random pairing vs doubly constrained gravity f(L) = L^b exp(cL), L in km along the network
(straight line x 1.35, floor lmin: ASSUMPTIONS), parameters from Rudnicki 2014 tab. 3-6. Destinations of the plans are used as attraction. usage: uv run python -W ignore reports/A5_tlo/grawitacja_literatura.py"""
import pandas as pd, zstandard, io, numpy as np
t=pd.read_csv(io.BytesIO(zstandard.ZstdDecompressor().stream_reader(open('output/asc_s2_final/run-S2-s4711/asc_S2_confirm_s4711/output_trips.csv.zst','rb')).read()),sep=';',low_memory=False)
t=t[t.person.astype(str).str.startswith('dp')]; a=t.end_activity_type.str.replace('_.*','',regex=True); h=t.start_activity_type.str.startswith('home')
F={'Lodz2000':dict(work=(-.76,-.046),education=(-1.27,-.18),inne=(-.74,-.23)),'Krakow2003':dict(work=(0,-.17),education=(-.4,-.23),inne=(-.85,-.22)),'Szczecin2010':dict(work=(-.39,-.12)),'Poznan2013':dict(work=(-.069,-.17))}
rng=np.random.default_rng(1)
def grav(o,d,b,c,lmin,detour=1.35,ipf=True):
    n=min(2500,len(o)); i=rng.choice(len(o),n,False); j=rng.choice(len(d),n,False)
    L=np.hypot(o[i,0][:,None]-d[j,0],o[i,1][:,None]-d[j,1])/1000; N=np.maximum(L*detour,lmin)
    W=N**b*np.exp(c*N)
    for _ in range(200 if ipf else 1):
        if ipf: W/=W.sum(0,keepdims=True)
        W/=W.sum(1,keepdims=True)
    return (W*L).sum()/W.sum(), (W*(L>8)).sum()/W.sum()
for p in ('work','education','shop','service','leisure','visit','health','escort'):
    q=t[h&(a==p)]; o=q[['start_x','start_y']].to_numpy(float); d=q[['end_x','end_y']].to_numpy(float)
    k=p if p in('work','education') else 'inne'; m=q.euclidean_distance/1000
    r=np.hypot(*(o-d[rng.permutation(len(d))]).T)/1000
    s=f'{p:10s} model {m.mean():.1f} (>8km {100*(m>8).mean():.0f}%) losowo {r.mean():.1f}'
    for c,f in F.items():
        if k in f:
            for lm in ((.5,1.) if c=='Lodz2000' else (.5,)):
                g=grav(o,d,*f[k],lm); s+=f' | {c} lmin{lm}: {g[0]:.1f} ({100*g[1]:.0f}%)'
    print(s)
