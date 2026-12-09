import pandas as pd, numpy as np
j=pd.read_pickle('/home/user/work/joined.pkl')
ori={1:'Ec',2:'Ec',3:'Wc',4:'Wc'}
caps={}
for i,o in ori.items():
    caps[i]=(j[f'p{i}']/j[o]).where(j[o]>3).quantile(.95)
mos=j.index.get_level_values(0)
jj=j[(mos>='2025-05')]
cm=[int(m[5:]) for m in jj.index.get_level_values(0)]; hr=jj.index.get_level_values(1)
rows=[]
for i,o in ori.items():
    pot=caps[i]*jj[o]; act=jj[f'p{i}']
    rows.append(pd.DataFrame({'s':i,'m':cm,'h':hr,'pot':pot.values,'act':act.values}))
R=pd.concat(rows); R['loss']=(R.pot-R.act).clip(lower=0)
R['am']=R.h<12
g=R.groupby(['m','h'])
act=g.act.sum()
K=float(__import__('os').environ.get('LK','1'))
def F(mask,share=1.0):
    share=share*K
    l=R[mask].groupby(['m','h']).loss.sum().reindex(act.index).fillna(0)*share
    return ((act+l)/act).clip(upper=3).fillna(1)
sc={'all':F(R.s>0),'east_am':F(R.s.isin([1,2])&R.am),'west_pm':F(R.s.isin([3,4])&~R.am),'opt30':F(R.s>0,0.3),'opt50':F(R.s>0,0.5)}
# unshaded shape per kWp
cap_tot=sum(caps.values())
noshade=(act+R.groupby(['m','h']).loss.sum()*K)
sc['unit_noshade_per_kWp']=(noshade/act).clip(upper=3).fillna(1)/(cap_tot*K**0) # multiply by actual P to get 1 kWp unshaded
pd.DataFrame(sc).to_pickle('factors.pkl')
print({k:round(v,2) for k,v in caps.items()}, 'cap_tot',round(cap_tot,2))
yr=R.groupby('s')[['pot','act','loss']].sum(); months=R.m.nunique(); print(yr.round(0)); print('months',sorted(R.m.unique()))
