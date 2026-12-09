import pandas as pd, numpy as np
df=pd.read_pickle('hh.pkl')
df['pvx']=df.pv.fillna(df.pv_ps); df['socx']=df.soc.fillna(df.soc_ps)
x=df['2026-07-18':].dropna(subset=['pvx','sc','socx']).copy(); x=x[x.sc>0.3]
x['hr']=x.index.hour; x['mo']=x.index.month
ok=x[(x.socx<97)|(x.fit>=0.0)]
ref=ok.groupby('hr').apply(lambda g:g.pvx.sum()/g.sc.sum())
c=x[(x.socx>=97)&(x.fit<0)&(x.index>='2026-10-03')].copy()
c['exp']=c.sc*c.hr.map(ref); c['loss']=(c.exp-c.pvx).clip(lower=0)
print(len(c), 'hours; pv',c.pvx.sum().round(0),'expected',c.exp.sum().round(0),'loss kWh',c.loss.sum().round(0))
print(c.groupby(c.index.date).loss.sum().round(1).to_string())
# how many hours negative FiT during daylight per month whole history
d=df[(df.index.hour>=7)&(df.index.hour<=16)]
print((d.fit<0).groupby(d.index.to_period('M')).sum().to_string())
