"""A1c plan prototype (docs/projekt/plan_a1c_cele.md): destinations of the A5 plans re-drawn with the Lodz 2000 distance functions, check against GUS travel times. usage: uv run python -W ignore reports/A5_tlo/prototyp_cele.py"""
# prototype: re-draw destinations of the A1b plans with the Lodz 2000 gravity functions; attraction = realised destinations of the plans (proxy)
import pandas as pd,numpy as np,time,json
A=pd.read_csv('scenarios/lodz/plans_a5_N1_10pct_dayplans_acts.csv'); print(A.cat.value_counts().to_dict())
PAR=dict(work=(-.76,-.046),school=(-1.27,-.18),oth=(-.74,-.23),nhb=(-.90,-.11)); DET=1.35; LM=.5
def f(km,k): b,c=PAR[k]; n=np.maximum(km*DET,LM); return n**b*np.exp(c*n)
cells={}
for c,g in A[A.cat!='home'].groupby('cat'):
    k=(g.x//300).astype(int)*100003+(g.y//300).astype(int); q=g.assign(k=k).groupby('k').agg(x=('x','mean'),y=('y','mean'),w=('x','size')); cells[c]=(q.x.values,q.y.values,q.w.values.astype(float))
H=A[A.cat=='home'].drop_duplicates('person').set_index('person')[['x','y']]
def balance(cat,kind,origins,it=60):  # doubly constrained: column factors so that every cell keeps its number of visits
    x,y,w=cells[cat]; o=origins.sample(min(4000,len(origins)),random_state=1).to_numpy(); F=f(np.hypot(o[:,[0]]-x,o[:,[1]]-y)/1000,kind); s=w/w.sum()*len(o); bal=np.ones(len(x))
    for _ in range(it):
        P=F*w*bal; P/=P.sum(1,keepdims=True); bal*=s/np.maximum(P.sum(0),1e-12)
    return bal
work_o=H.loc[A[A.cat=='work'].person.unique()]; sch_o=H.loc[A[A.cat=='school'].person.unique()]
def run(double,anchor):
    rng=np.random.default_rng(5); bal={'work':balance('work','work',work_o) if double else 1,'school':balance('school','school',sch_o)}
    out=[]; fixed={}
    for p,g in A.groupby('person',sort=False):
        hx,hy=H.loc[p]; cx,cy,cc=None,None,None
        for cat in g.cat.values:
            if cat=='home': x,y=hx,hy
            elif cat in('work','school') and (p,cat) in fixed: x,y=fixed[p,cat]
            else:
                X,Y,w=cells[cat]; kind=cat if cat in('work','school') else 'oth'
                if cat in('work','school'): W=w*bal[cat]*f(np.hypot(X-hx,Y-hy)/1000,kind)
                else:
                    if cc!='home': kind='nhb'
                    W=w*f(np.hypot(X-cx,Y-cy)/1000,kind)
                    if anchor and cc!='home': W=W*f(np.hypot(X-hx,Y-hy)/1000,'oth')
                j=rng.choice(len(X),p=W/W.sum()); x,y=X[j],Y[j]
                if cat in('work','school'): fixed[p,cat]=(x,y)
            if cc is not None: out.append((p,cc,cat,np.hypot(x-cx,y-cy)/1000))
            cx,cy,cc=x,y,cat
    return pd.DataFrame(out,columns=['p','o','d','km'])
A['px'],A['py'],A['pc'],A['pp'],A['m']=A.x.shift(),A.y.shift(),A.cat.shift(),A.person.shift(),A.mode_next.shift()
B=A[A.person==A.pp]; R={'teraz':pd.DataFrame(dict(p=B.person.values,o=B.pc.values,d=B.cat.values,km=np.hypot(B.x-B.px,B.y-B.py).values/1000))}
t=time.time(); R['grawitacja, praca z wiezami']=run(True,False); print('s',round(time.time()-t)); R['+ kotwica domu']=run(True,True); R['bez wiezow pracy']=run(False,False)
em=B.m.values
for n,r in R.items():
    print('\n',n,'n',len(r),'srednia',round(r.km.mean(),2),'mediana',round(r.km.median(),2),'<1km %',round((r.km<1).mean()*100,1),'1-2',round(((r.km>=1)&(r.km<2)).mean()*100,1),'>8km %',round((r.km>8).mean()*100,1),'| km nog auto startowo',round(r.km[em=='car'].sum()))
    print(r[r.d!='home'].groupby('d').km.mean().round(1).to_dict(),'nie z domu',round(r.km[(r.o!='home')&(r.d!='home')].mean(),1))
# independent check: each trip gets mode+time of a random simulated S2 trip of the same length (congestion as in S2), compared with GUS tab. 11
import io,zstandard
t=pd.read_csv(io.BytesIO(zstandard.ZstdDecompressor().stream_reader(open('output/asc_s2_final/run-S2-s4711/asc_S2_confirm_s4711/output_trips.csv.zst','rb')).read()),sep=';',low_memory=False)
t=t[t.person.astype(str).str.startswith('dp')]; t['tt']=pd.to_timedelta(t.trav_time).dt.total_seconds()/60; t['b']=(t.euclidean_distance/250).astype(int).clip(upper=70)
g=np.array(json.load(open('reports/A1_plany_dnia/a1_walidacja.json',encoding='utf8'))['czas']['gus']); E=[0,5,10,15,20,25,30,40,50,60,90,120,1e9]; pool={b:q for b,q in t.groupby('b')}
print('\nGUS >40 min %',round(g[7:].sum()*100,1))
for n,r in R.items():
    b=(r.km*4).astype(int).clip(upper=70); rng=np.random.default_rng(3); T=[];M=[];K=[]
    for bb,q in r.groupby(b):
        s=pool[min(pool,key=lambda z:abs(z-bb))]; i=rng.integers(0,len(s),len(q)); T.append(s.tt.values[i]); M.append(s.main_mode.values[i]); K.append(s.traveled_distance.values[i]/1000)
    T,M,K=map(np.concatenate,(T,M,K)); h=np.histogram(T,E)[0]/len(T)
    print(n,'TV',round(abs(h-g).sum()/2,3),'>40 %',round(h[7:].sum()*100,1),'sr min',round(T.mean(),1),'tryby',(pd.Series(M).value_counts(normalize=True)*100).round(1).to_dict(),'auto km/dobe mln',round(K[M=='car'].sum()*10/1e6,2))
