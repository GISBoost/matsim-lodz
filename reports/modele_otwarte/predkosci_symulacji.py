"""Simulated door-to-door speeds of residents by mode and in-vehicle car speed by hour (A5, seed 4711). Run from the repo root."""
import pandas as pd,numpy as np,glob,gzip
from lxml import etree
f=glob.glob('output/a5_full/a5-run-s4711/**/output_trips.csv.zst',recursive=True)[0]
t=pd.read_csv(f,sep=';',low_memory=False); t['pre']=t.person.astype(str).str.extract(r'^([a-zA-Z]*)')[0]; print(t.groupby('pre').size().to_dict(), t.person.head(3).tolist())
res=set(pd.read_csv('scenarios/lodz/plans_a5_N1_10pct_dayplans_persons.csv').iloc[:,0].astype(str)) if glob.glob('scenarios/lodz/plans_a5_N1_10pct_dayplans_persons.csv') else None
r=t[t.pre=='dp']
r=r.assign(h=pd.to_timedelta(r.trav_time).dt.total_seconds()/3600,H=pd.to_timedelta(r.dep_time).dt.total_seconds()//3600,bee=r.euclidean_distance/1000,km=r.traveled_distance/1000)
print('podroze mieszkancow',len(r))
print(r.groupby('main_mode').apply(lambda g:pd.Series(dict(n=len(g),udzial=round(100*len(g)/len(r),1),km_med=round(g.km.median(),1),km_sr=round(g.km.mean(),1),min_sr=round(g.h.mean()*60,1),v_droga=round(g.km.sum()/g.h.sum(),1),v_linia=round(g.bee.sum()/g.h.sum(),1),kret=round(g.km.sum()/g.bee.sum(),2))),include_groups=False).to_string())
c=r[r.main_mode=='car']; print('auto km/h po drodze wg godziny',c.groupby('H').apply(lambda g:round(g.km.sum()/g.h.sum(),1),include_groups=False).to_dict())
b=pd.cut(r.km,[0,2,5,10,20,999]); x=pd.crosstab(b,r.main_mode,normalize='index').mul(100).round(1); print(x.to_string())
D=glob.glob('output/a5_full/a5-run-s4711/**/output_events.xml.zst',recursive=True)[0]; print(D)
fs=pd.read_csv(D.replace('events.xml','links.csv'),sep=';',low_memory=False).set_index('link'); L=fs.length.to_dict(); V=fs.freespeed.to_dict()
# car links of resident drivers only: in-vehicle speed and free-flow time
import re,zstandard,io
pe=re.compile(r'time="([\d.]+)" type="(entered link|left link|vehicle enters traffic|vehicle leaves traffic)"(.*)'); st={};acc={}
for s in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(open(D,'rb')),encoding='utf8'):
    m=pe.search(s)
    if not m: continue
    v=re.search(r'vehicle="([^"]+)"',m[3]); 
    if not v or not v[1].startswith('dp'): continue
    v=v[1]; tm=float(m[1]); l=re.search(r' link="([^"]+)"',m[3])[1]
    if m[2]=='vehicle enters traffic': st[v]=[tm,0.,0.,tm]
    elif v in st:
        if m[2]=='left link' and tm>st[v][0]+0: pass
        if m[2]=='entered link': st[v][1]+=L[l]; st[v][2]+=L[l]/V[l]
        if m[2]=='vehicle leaves traffic':
            a=st.pop(v); H=int(a[0]//3600); q=acc.setdefault(H,[0,0,0,0]); q[0]+=a[1];q[1]+=tm-a[0];q[2]+=a[2];q[3]+=1
T=np.array([acc[h] for h in sorted(acc)])
for h,q in zip(sorted(acc),T): print(h,'n',int(q[3]),'km/h',round(q[0]/q[1]*3.6,1),'swobodna',round(q[0]/q[2]*3.6,1))
S=T.sum(0); print('razem w pojezdzie km/h',round(S[0]/S[1]*3.6,1),'swobodna',round(S[0]/S[2]*3.6,1),'sr km',round(S[0]/S[3]/1000,1))
