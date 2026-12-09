import pandas as pd, numpy as np
df=pd.read_pickle('hh.pkl')
df['pvx']=df.pv.fillna(df.pv_ps)
df['socx']=df.soc.fillna(df.soc_ps)
x=df['2026-07-18':].dropna(subset=['pvx','sc','socx']).copy()
x=x[x.sc>0.5]
x['hr']=x.index.hour
x['cls']=np.select([x.socx<95,(x.socx>=99)&(x.fit>=0.0),(x.socx>=99)&(x.fit<0)],['a_soc<95','b_full_pos','c_full_neg'],'other')
x['r']=x.pvx/x.sc
g=x.groupby(['hr','cls']).agg(n=('r','size'),pv=('pvx','sum'),sc=('sc','sum'))
g['ratio']=g.pv/g.sc
print(g.ratio.unstack().round(2).to_string()); print(g.n.unstack().to_string())
tot=x.groupby('cls').agg(n=('r','size'),pv=('pvx','sum'),sc=('sc','sum')); tot['ratio']=tot.pv/tot.sc; print(tot.round(2))
