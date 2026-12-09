# Solar shortfall study (Dec 2026)

Inputs: HA long-term stats in data/battery_sizing/ (per-MPPT power/voltage/current, Jul 2024 - Nov 2026),
Open-Meteo archive irradiance for -27.83,153.03 reduced to month-hour unit yields (kWh/kWp) for
E (95 deg) and W (275 deg) planes at 22 deg tilt (mh.txt: "month hour E W").

- a1-a3: per-string monthly energy, voltages/currents, export/SoC series
- a4-a5: actual vs Solcast by battery state; negative-price curtailment estimate
- a6-a7: per-string capacity (95th pct of actual/model) and shading loss by month/hour
- factors.py + sim_pv_scenarios.py: PV scenario factors fed to the battery-sizing 48 h LP (20 kWh)

Results (per year): shading ~7,000 kWh (~38% of unshaded potential); negative-price curtailment ~250 kWh;
export limit / full battery / clipping: no measurable loss. Removing all shade: +7,200 kWh, ~$530/yr
perfect-foresight, ~$360/yr realistic (x0.68).
