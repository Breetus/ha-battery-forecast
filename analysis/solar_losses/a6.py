import pandas as pd, numpy as np
mh=pd.read_pickle('mh.pkl'); mh=mh.set_index(['mo','hr'])
d=pd.read_pickle('mppt.pkl')[[f'p{i}' for i in range(1,5)]]/1000
# valid days: drop gaps (days with any NaN or daily total 0 during daylight)
day=d.resample('D').sum(min_count=20)
good=day[(day.sum(axis=1)>1)].index
d=d[pd.Index(d.index.normalize()).isin(good)]
cnt=d.groupby([d.index.strftime('%Y-%m'), d.index.hour]).size()
a=d.groupby([d.index.strftime('%Y-%m'), d.index.hour]).sum()
a.index.names=['mo','hr']
# days per month present vs days in month: scale model by coverage
days_present=pd.Series(pd.Index(d.index.normalize()).unique()).groupby(lambda i:0).size()
dp=pd.Series(pd.Index(d.index.normalize().unique())).dt.strftime('%Y-%m').value_counts()
dim={m:pd.Period(m).days_in_month for m in mh.index.get_level_values(0).unique()}
j=a.join(mh,how='inner')
j['cov']=[dp.get(m,0)/dim[m] for m in j.index.get_level_values(0)]
j=j[j['cov']>0.6]
j['Ec']=j.E*j['cov']; j['Wc']=j.W*j['cov']
j.to_pickle('joined.pkl')
for i in range(1,5):
    for o in ['Ec','Wc']:
        r=(j[f'p{i}']/j[o]).where(j[o]>3)
        print(f'p{i} vs {o}: max {r.max():.2f} q95 {r.quantile(.95):.2f}', r.idxmax())
