import pandas as pd, numpy as np
df=pd.read_pickle('sel.pkl'); df['t']=pd.to_datetime(df.start_utc)
def ser(sid,col): 
    g=df[df.statistic_id==sid].set_index('t')[col]; return g[~g.index.duplicated()]
idx=pd.date_range('2024-07-23T03:00Z','2026-12-08T19:00Z',freq='h')
H=pd.DataFrame(index=idx)
sg='sensor.sh10rs_a23c0403078_'
for k,s in dict(pv='total_pv_yield',imp='total_purchased_energy',exp='total_feed_in_energy',ch='total_battery_charging_energy',dis='total_battery_discharging_energy').items():
    H['sg_'+k]=ser(sg+s,'change')
for k,s in dict(pv='solar_energy',imp='grid_import',exp='grid_export',ch='battery_charge',dis='battery_discharge',load='load').items():
    H['ps_'+k]=ser('sensor.power_sync_daily_'+s,'change')
for k,s in dict(pv='power_sync_solar_power',grid='power_sync_grid_power',load='power_sync_home_load',bc='ps_battery_charging_power',bd='ps_battery_discharging_power',gi='ps_grid_import_power',ge='ps_grid_export_power').items():
    H['psm_'+k]=ser('sensor.'+s,'mean')
H['ev_kw']=ser('sensor.ev_charging_power','mean')/1000
H['sg_soc']=ser(sg+'battery_level_soc','mean'); H['sg_loadkw']=ser(sg+'total_load_active_power','mean')
H['buy']=ser('sensor.jimboombasolar_general_price','mean'); H['fit']=ser('sensor.jimboombasolar_feed_in_price','mean')
H['buy2']=ser('sensor.amber_express_home_general_price','mean'); H['fit2']=ser('sensor.amber_express_home_feed_in_price','mean')
H['soh']=ser('sensor.sbh200v11_s2404137150_battery_health_soh','mean')
H.to_pickle('H.pkl')
pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
print(H.describe().T[['count','mean','min','max']])
# overlap comparison
o=H['2026-08-15':'2026-11-21']
print(o[['sg_pv','ps_pv','sg_imp','ps_imp','sg_exp','ps_exp','sg_ch','ps_ch','sg_dis','ps_dis']].sum())
