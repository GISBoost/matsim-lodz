import pandas as pd, numpy as np
from scipy.optimize import nnls
g=pd.read_pickle("output/d33/legs_d33b.pkl"); bz=set(pd.read_csv("scenarios/lodz/demand/border_zones.csv",dtype=str).link)
bl=set(pd.read_csv("scenarios/lodz/demand/border_links.csv",dtype=str).link)|bz
k=g.pid.str[0]; bs,be=g.s.isin(bl),g.e.isin(bl)
g["c"]=np.select([k=="h",(k=="t")&bs&be,(k=="t")&(bs|be),k=="t",g.pid.str.startswith("dR"),k=="d",k=="c",k=="o"],["heavy","tranzyt","granica","wewn","ring","lodz","przyj","wyj"],"inne")
print(g.groupby("c").agg(nog=("pid","size"),km=("dist",lambda x:x.mean()/1000),v=("dist","sum")).assign(nog=lambda t:t.nog*10,mln_km=lambda t:t.v/1e8).drop(columns="v").round(2))
h=g.explode("hit").dropna(subset=["hit"]); X=h.pivot_table(index="hit",columns="c",values="pid",aggfunc="size",fill_value=0)*10
m=pd.read_csv("reports/D33/walidacja_d33b/liczniki_model.csv",dtype={"nr":str}).query("src=='GPR'").set_index("nr")
X=X.reindex(m.index).fillna(0); cols=["tranzyt","granica","wewn","ring","lodz","przyj","wyj"]
t=m[["droga","fit","obs_l","mod_l"]].join(X[cols].astype(int)); t["d"]=t.mod_l-t.obs_l
print(t.reindex(t.d.abs().sort_values(ascending=False).index).head(20).to_string())
A=np.c_[X.tranzyt,X.granica+X.wewn,X.ring,X.lodz,X.przyj+X.wyj]; f=m.fit.values; o=m.obs_l.values
for w,nm in ((1/np.sqrt(o),"wagi 1/sqrt"),(np.ones(len(o)),"bez wag")):
    b=nnls(A[f]*w[f,None],o[f]*w[f])[0]; p=A@b
    e=lambda q,s:100*np.sqrt(((q-o)[s]**2).mean())/o[s].mean()
    print(nm,"skale [tranzyt, tlo wewn+granica, ring, lodz, dojazdy]",b.round(2),"%RMSE fit/val",round(e(p,f),1),round(e(p,~f),1),"| bez skal",round(e(A.sum(1),f),1),round(e(A.sum(1),~f),1))
