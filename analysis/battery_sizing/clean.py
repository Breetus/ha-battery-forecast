import pandas as pd, numpy as np
df=pd.read_pickle('sel.pkl'); df['t']=pd.to_datetime(df.start_utc)
H=pd.read_pickle('H.pkl')
sg='sensor.sh10rs_a23c0403078_'
lim=dict(pv=16,imp=16,exp=11,ch=11,dis=11)
for k,s in dict(pv='total_pv_yield',imp='total_purchased_energy',exp='total_feed_in_energy',ch='total_battery_charging_energy',dis='total_battery_discharging_energy').items():
    g=df[df.statistic_id==sg+s].set_index('t')['state']; g=g[~g.index.duplicated()].reindex(H.index)
    g=g.where(g>1000)   # glitches to ~0
    # remove values that drop below previous valid (reset glitches)
    cm=g.cummax(); g=g.where(g>=cm-0.05)
    g=g.where(g.diff(-1).abs()<500)  # spike up then down
    g=g.interpolate(limit_area='inside')
    d=g.diff()
    bad=(d<-0.05)|(d>lim[k])
    print(k,'bad',bad.sum(),'nan',d.isna().sum())
    H['c_'+k]=d.where(~bad)
o=H['2026-08-15':'2026-11-21']
print(o[['c_pv','ps_pv','c_imp','ps_imp','c_exp','ps_exp','c_ch','ps_ch','c_dis','ps_dis']].sum())
H['c_load']=H.c_pv+H.c_imp-H.c_exp-H.c_ch+H.c_dis
print('load from sg (overlap)',o.eval('c_pv+c_imp-c_exp-c_ch+c_dis').sum(),'ps load+ev', o.ps_load.clip(lower=0).sum(), (o.psm_load.sum()), o.ev_kw.fillna(0).sum())
H.to_pickle('H2.pkl')
# yearly totals
y=H[['c_pv','c_imp','c_exp','c_ch','c_dis','c_load']].resample('YS').sum(); print(y)
