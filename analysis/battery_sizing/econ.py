import pandas as pd, numpy as np, re, glob, json
tz='Australia/Brisbane'; cut=pd.Timestamp('2025-12-01',tz=tz)
rows=[]
for f in glob.glob('res/C*_e0.94_w0.03_cap1e+09.pkl'):
    C=float(re.search(r'C([\d.]+)_',f).group(1)); R=pd.read_pickle(f)
    y1=R.cost[R.index<cut].sum(); y2=R.cost[R.index>=cut].sum()
    rows.append(dict(C=C,y1=y1,y2=y2,avg=(y1+y2)/2,dis=R.d.sum()/2,imp=R.imp.sum()/2,exp=R.exp.sum()/2))
T=pd.DataFrame(rows).sort_values('C').set_index('C')
base=T.loc[0]
T['save_vs_none']=base.avg-T.avg
T['marg_per_5']=-T.avg.diff()
REAL=0.682
T['marg_real']=T.marg_per_5*REAL
pvf=sum(0.98**(t-1)/1.05**t for t in range(1,11))
T['marg_pv10']=T.marg_real*pvf
print('PVF',round(pvf,3))
print(T.round(0))
T.to_csv('table.csv')
