import pandas as pd, numpy as np
h=pd.read_pickle('h.pkl')
h['t']=pd.to_datetime(h.start_utc).dt.tz_convert('Australia/Brisbane')
def s(id,col='mean'):
    d=h[h.statistic_id==id].set_index('t')[col]; return d
P={i:s(f'sensor.sh10rs_a23c0403078_mppt{i}_power') for i in range(1,5)}
Pm={i:s(f'sensor.sh10rs_a23c0403078_mppt{i}_power','max') for i in range(1,5)}
V={i:s(f'sensor.sh10rs_a23c0403078_mppt{i}_voltage','max') for i in range(1,5)}
I={i:s(f'sensor.sh10rs_a23c0403078_mppt{i}_current','max') for i in range(1,5)}
dc=s('sensor.sh10rs_a23c0403078_total_dc_power'); dcm=s('sensor.sh10rs_a23c0403078_total_dc_power','max')
df=pd.DataFrame({**{f'p{i}':P[i] for i in P},**{f'pm{i}':Pm[i] for i in P},**{f'v{i}':V[i] for i in P},**{f'i{i}':I[i] for i in P},'dc':dc,'dcm':dcm})
df.to_pickle('mppt.pkl')
print(df.describe().T[['count','mean','max']])
m=(df[[f'p{i}' for i in range(1,5)]].resample('MS').sum()/1000)
m['dc_kWh']=df.dc.resample('MS').sum()
print(m.round(0))
# yearly
ty=s('sensor.sh10rs_a23c0403078_total_pv_yield','state')
print(ty.resample('MS').last().diff().round(0))
