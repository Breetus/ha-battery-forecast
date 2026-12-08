import pandas as pd, sys
ids = ["sensor.sh10rs_a23c0403078_total_pv_yield","sensor.sh10rs_a23c0403078_total_purchased_energy",
"sensor.sh10rs_a23c0403078_total_feed_in_energy","sensor.sh10rs_a23c0403078_total_battery_charging_energy",
"sensor.sh10rs_a23c0403078_total_battery_discharging_energy","sensor.sh10rs_a23c0403078_battery_level_soc",
"sensor.jimboombasolar_general_price","sensor.jimboombasolar_feed_in_price",
"sensor.amber_express_home_general_price","sensor.amber_express_home_feed_in_price",
"sensor.power_sync_daily_grid_import","sensor.power_sync_daily_grid_export","sensor.power_sync_daily_solar_energy",
"sensor.power_sync_daily_battery_charge","sensor.power_sync_daily_battery_discharge","sensor.power_sync_daily_load",
"sensor.power_sync_battery_level","sensor.power_sync_grid_power","sensor.power_sync_solar_power","sensor.power_sync_home_load",
"sensor.ps_battery_charging_power","sensor.ps_battery_discharging_power","sensor.ps_grid_import_power","sensor.ps_grid_export_power",
"sensor.ev_charging_power","sensor.sh10rs_a23c0403078_total_load_active_power","sensor.power_sync_daily_import_cost","sensor.power_sync_daily_export_earnings",
"sensor.sbh200v11_s2404137150_battery_health_soh","sensor.sh10rs_a23c0403078_purchased_power","sensor.sh10rs_a23c0403078_total_export_active_power"]
df = pd.read_csv("/home/user/ha-battery-forecast/data/battery_sizing/stats_hour.csv.gz")
df = df[df.statistic_id.isin(ids)]
df.to_pickle("/home/user/work/sel.pkl")
print(df.groupby("statistic_id").size())
