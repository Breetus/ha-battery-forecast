import pandas as pd, numpy as np, pvlib
lat,lon,alt=-27.83,153.03,60
loc=pvlib.location.Location(lat,lon,'Australia/Brisbane',alt)
def unit(times, az, tilt=22):
    # times: hourly period starts; sample every 5 min, average to hourly
    t5=pd.date_range(times.min(), times.max()+pd.Timedelta('55min'), freq='5min', tz='Australia/Brisbane')
    cs=loc.get_clearsky(t5, model='ineichen')
    sp=loc.get_solarposition(t5)
    poa=pvlib.irradiance.get_total_irradiance(tilt,az,sp.apparent_zenith,sp.azimuth,cs.dni,cs.ghi,cs.dhi,albedo=0.2)
    aoi=pvlib.irradiance.aoi(tilt,az,sp.apparent_zenith,sp.azimuth)
    iam=pvlib.iam.ashrae(aoi)
    eff=poa.poa_direct*iam+poa.poa_diffuse
    tc=pvlib.temperature.sapm_cell(poa.poa_global, 30, 1.5, **pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS['sapm']['close_mount_glass_glass'])
    p=pvlib.pvsystem.pvwatts_dc(eff,tc,1.0,-0.0035)*0.93  # kW per kWp, wiring/soiling/mismatch/inverter ~7%
    out=pd.DataFrame({'p':p.fillna(0).clip(lower=0),'beam':(poa.poa_direct*iam).fillna(0),'poa':eff.fillna(0)})
    return out.resample('h').mean()
