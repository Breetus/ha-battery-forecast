import pandas as pd, numpy as np
h=pd.read_pickle('h.pkl'); h['t']=pd.to_datetime(h.start_utc).dt.tz_convert('Australia/Brisbane')
def s(i,c='mean'): return h[h.statistic_id==i].set_index('t')[c]
S='sensor.sh10rs_a23c0403078_'
df=pd.DataFrame({'pv':s(S+'total_dc_power'),'pv_ps':s('sensor.power_sync_solar_power'),
 'soc':s(S+'battery_level_soc'),'soc_ps':s('sensor.power_sync_battery_level'),'socmin':s(S+'battery_level_soc','min'),
 'exp':s(S+'total_export_active_power'),'expmax':s(S+'total_export_active_power','max'),
 'exp_ps':s('sensor.ps_grid_export_power'),'fit':s('sensor.jimboombasolar_feed_in_price'),'fitmin':s('sensor.jimboombasolar_feed_in_price','min'),
 'buy':s('sensor.jimboombasolar_general_price'),
 'sc':s('sensor.solcast_pv_forecast_power_now')/1000,'lim':s('sensor.power_sync_network_export_limit'),
 'load':s(S+'total_load_active_power'),'ldps':s('sensor.power_sync_home_load')})
df.to_pickle('hh.pkl')
print(df.describe().T.round(2))
print(df['2026-11-20':'2026-11-23 12:00'].iloc[::3].round(2).to_string())
