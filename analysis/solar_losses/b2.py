import pandas as pd, numpy as np
from model import unit
d=pd.read_pickle('mppt.pkl')['2025-05-12':'2026-07-31']
kw={1:5.05,2:5.05,3:4.63,4:2.95}; az={1:95,2:95,3:275,4:275}
idx=pd.date_range('2025-05-12','2026-07-31 23:00',freq='h',tz='Australia/Brisbane')
U={95:unit(idx,95).p, 275:unit(idx,275).p}
pd.to_pickle(U,'U.pkl')
dd=d[[f'p{i}' for i in kw]].resample('D').sum(min_count=20)/1000
rows=[]
for m,g in dd.groupby(dd.index.month):
    # clearest days: top 3 by total
    top=g.sum(axis=1).nlargest(3).index
    r={'m':m}
    for i in kw:
        mod=sum(U[az[i]][str(t.date())].sum() for t in top)*kw[i]
        r[i]=g.loc[top,f'p{i}'].sum()/mod
    tot_mod=sum(sum(U[az[i]][str(t.date())].sum() for t in top)*kw[i] for i in kw)
    r['all']=g.loc[top].sum().sum()/tot_mod; r['best_day_kWh']=g.loc[top].sum(axis=1).mean(); r['model_kWh']=tot_mod/3
    rows.append(r)
print(pd.DataFrame(rows).set_index('m').round(2).to_string())
# hourly clear-hour ratio by string at top days, by hour
