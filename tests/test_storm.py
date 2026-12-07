"""Storm days: no selling to the grid; the battery otherwise works as usual."""
from datetime import date, datetime, timedelta

from custom_components.energy_planner.forecast import mark_storm_slots, storm_days, storm_warning
from custom_components.energy_planner.planner import MODE_DISCHARGE, Params, plan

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
    base = dict(battery_soc_pct=90, deadlines=[PEAK, PEAK2])
    base.update(kw)
    return Params(**base)


def test_sells_on_a_normal_day():
    result = plan(_slots([]), _params())
    assert any(s.mode == MODE_DISCHARGE for s in result.steps)


def test_storm_day_sells_nothing_but_the_house_still_uses_the_battery():
    normal = plan(_slots([]), _params())
    result = plan(_slots([STORM_DAY]), _params())
    storm = [s for s in result.steps if s.storm]
    assert storm and all(s.start.date() == STORM_DAY for s in storm)
    assert not any(s.mode == MODE_DISCHARGE for s in storm)
    # The battery runs the house in the evening peak instead of being sold.
    evening = [s for s in storm if s.start >= PEAK]
    assert any(s.battery_kw < -0.5 for s in evening)
    assert all(s.grid_kw >= -0.01 or s.solar_kw > s.load_kw for s in evening)
    # Charging is planned the same way as usual (same deadline target).
    assert result.battery_soc_at_deadline == normal.battery_soc_at_deadline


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
