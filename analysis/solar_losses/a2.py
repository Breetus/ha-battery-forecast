import pandas as pd, numpy as np
from model import unit
d=pd.read_pickle('mppt.pkl')
idx=pd.date_range('2025-12-01','2025-12-31 23:00',freq='h',tz='Australia/Brisbane')
for name,az in [('E',95),('W',275),('N',0)]:
    u=unit(idx,az).p
    prof=u.groupby(u.index.hour).max()
    print(name,(prof/prof.max()).round(2).iloc[5:19].tolist(), 'kWh/kWp/day clear',round(u.resample('D').sum().max(),2))
x=d[d.index.month.isin([12])]
q=x.groupby(x.index.hour)[[f'p{i}' for i in range(1,5)]].quantile(.97)
print((q/q.max()).round(2).iloc[5:19].T.to_string())
