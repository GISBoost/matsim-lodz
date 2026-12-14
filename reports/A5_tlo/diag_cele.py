# A5 diagnosis: resident car trips over SMH counters by purpose (work at either end) and straight-line length. usage: uv run python -W ignore reports/A5_tlo/diag_cele.py
import json,zstandard,pandas as pd,numpy as np
from lxml import etree
from collections import defaultdict
c=pd.read_csv('scenarios/lodz/validation/liczniki_linki.csv',dtype={'link':str,'nr':str}); c=c[c.klasa=='SMH']
l2n=dict(zip(c.link,c.nr)); rows=[]
f=zstandard.ZstdDecompressor().stream_reader(open('output/asc_s2_final/run-S2-s4711/asc_S2_confirm_s4711/output_plans.xml.zst','rb'))
for _,p in etree.iterparse(f,tag='person'):
    if p.get('id').startswith('dp'):
        pl=[x for x in p.findall('plan') if x.get('selected')=='yes'][0]; prev=None; hits=[]; dist=0; px=None
        for e in pl:
            if e.tag=='activity' and 'interaction' not in e.get('type'):
                xy=(float(e.get('x')),float(e.get('y')))
                if prev is not None:
                    t={prev,e.get('type').split('_')[0]}; pur='praca' if 'work' in t else 'inne'
                    bl=np.hypot(xy[0]-px[0],xy[1]-px[1])/1000
                    rows+=[(n,pur,bl) for n in hits]
                prev=e.get('type').split('_')[0]; px=xy; hits=[]
            elif e.tag=='leg' and e.get('mode')=='car':
                r=e.find('route'); hits+=list({l2n[l] for l in (r.text or '').split()[1:] if l in l2n})
    p.clear()
d=pd.DataFrame(rows,columns=['nr','cel','km']); g=d.groupby('nr')
o=pd.DataFrame({'n':g.size()*10,'praca_%':g.cel.apply(lambda x:(x=='praca').mean()*100).round(),'km_lin':g.km.mean().round(1),'>8km_%':g.km.apply(lambda x:(x>8).mean()*100).round()})
o['pomiar']=(c.lekkie_osob_dr*0+c.lekkie_osob_dr*c.udzial_kier+c.lekkie_ciez_dr*c.udzial_kier).groupby(c.nr).sum().round()
print(o.to_string()); print(d.km.mean(),(d.cel=='praca').mean())
