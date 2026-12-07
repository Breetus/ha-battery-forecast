"""Storm backup: no sales on storm days, and the battery kept charged for a blackout."""
from datetime import date, datetime, timedelta

from custom_components.energy_planner.forecast import mark_storm_slots, storm_days, storm_warning
from custom_components.energy_planner.planner import MODE_CHARGE, MODE_DISCHARGE, Params, plan

from .helpers import BNE, day_slots

START = datetime(2026, 10, 30, 20, 0, tzinfo=BNE)
PEAK = datetime(2026, 10, 31, 16, 0, tzinfo=BNE)
PEAK2 = PEAK + timedelta(days=1)
STORM_DAY = date(2026, 10, 31)


def _slots(storm_dates, **kw):
    slots = day_slots(START, **kw)
    mark_storm_slots(slots, set(storm_dates), BNE)
    return slots


def _params(**kw):
    base = dict(battery_soc_pct=90, deadlines=[PEAK, PEAK2], storm_reserve_pct=80)
    base.update(kw)
    return Params(**base)


def test_sells_on_a_normal_day():
    result = plan(_slots([]), _params())
    assert any(s.mode == MODE_DISCHARGE for s in result.steps)


def test_no_sales_on_a_storm_day_and_battery_stays_at_backup():
    result = plan(_slots([STORM_DAY]), _params())
    storm = [s for s in result.steps if s.storm]
    assert storm and all(s.start.date() == STORM_DAY for s in storm)
    assert not any(s.mode == MODE_DISCHARGE for s in storm)
    # From the time the battery reaches the reserve, the house doesn't take it lower.
    reached = next(i for i, s in enumerate(storm) if s.battery_soc_pct >= 79.9)
    assert all(s.battery_soc_pct >= 79.9 for s in storm[reached:])


def test_storm_day_charges_to_the_reserve_before_the_peak_and_not_after():
    # A dull storm day: the battery needs grid energy to reach 90% backup.
    result = plan(_slots([STORM_DAY], solar_peak=1.0), _params(battery_soc_pct=30, storm_reserve_pct=90))
    assert result.battery_soc_at_deadline >= 89.5
    storm = [s for s in result.steps if s.storm]
    assert any(s.mode == MODE_CHARGE and s.start < PEAK for s in storm)
    assert not any(s.mode == MODE_CHARGE and s.start >= PEAK for s in storm)


def test_storm_reserve_off_still_blocks_sales():
    result = plan(_slots([STORM_DAY]), _params(storm_reserve_pct=0))
    assert not any(s.mode == MODE_DISCHARGE for s in result.steps if s.storm)


def test_storm_days_from_conditions_and_text():
    forecast = [
        {"datetime": "2026-12-06T14:00:00+00:00", "condition": "lightning-rainy", "precipitation_probability": 60},
        {"datetime": "2026-12-07T14:00:00+00:00", "condition": "rainy", "short_text": "Possible storm."},
        {"datetime": "2026-12-08T14:00:00+00:00", "condition": "sunny", "short_text": "Sunny."},
        {"datetime": "2026-12-09T14:00:00+00:00", "condition": "lightning", "precipitation_probability": 20},
        {"datetime": "2026-12-10T14:00:00+00:00", "condition": "partlycloudy", "detailed_description": "A thunderstorm likely."},
    ]
    days = storm_days(forecast, BNE)
    assert set(days) == {date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 10), date(2026, 12, 11)}
    # With a minimum chance of rain, the 20% day drops out; days without a chance stay.
    days = storm_days(forecast, BNE, min_chance=30)
    assert set(days) == {date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 11)}
    assert "lightning-rainy" in days[date(2026, 12, 7)]


def test_text_without_storm_words_is_ignored():
    forecast = [{"datetime": "2026-12-06T14:00:00+00:00", "condition": "cloudy", "short_text": "Showers. Brainstorming? No."}]
    assert storm_days(forecast, BNE) == {}


def test_storm_warning_from_bom_list():
    assert storm_warning([]) is None
    assert storm_warning([{"type": "flood_watch", "title": "Flood Watch"}]) is None
    assert storm_warning([{"type": "severe_thunderstorm_warning", "title": "Severe Thunderstorm Warning"}]) == "Severe Thunderstorm Warning"
