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

Update (user, 2026-12-09): 32 x EGing 415 W + 10 x Canadian Solar 440 W = 17.68 kWp, 42 panels; strings
rearranged May 2025. String voltages fit 12/12/11/7 panels. b1-b2: clear-day check with nameplate: noon
hours reach ~92% of clear-sky, whole clear days only ~50-55% -> shade. factors.py LK=1.3 gives the
nameplate-based upper case (shade ~8,500 kWh/yr, all shade removed ~$400/yr realistic).
