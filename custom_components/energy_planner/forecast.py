"""Turn raw price, solar and load data into planner slots.

No Home Assistant imports: everything here takes plain Python data.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .planner import Slot


@dataclass
class Interval:
    start: datetime
    end: datetime
    value: float


def parse_time(value) -> datetime | None:
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


_DURATION = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?$")


def _parse_duration(value) -> timedelta | None:
    if isinstance(value, (int, float)):
        return timedelta(minutes=value)
    if isinstance(value, str):
        m = _DURATION.match(value)
        if m and (m.group(1) or m.group(2)):
            return timedelta(hours=int(m.group(1) or 0), minutes=int(m.group(2) or 0))
    return None


# When Amber gives two prices for the same interval, the settled or live price
# beats the forecast.
_TYPE_RANK = {"ActualInterval": 3, "CurrentInterval": 2, "ForecastInterval": 1}


def parse_amber(intervals: list[dict]) -> tuple[list[Interval], list[Interval]]:
    """Split Amber intervals into (import $/kWh, export $/kWh earned).

    Accepts both the raw Amber API shape that PowerSync keeps (camelCase,
    c/kWh, feed-in negative when you earn) and the official Home Assistant
    Amber integration's forecast attributes (snake_case, $/kWh, feed-in
    already positive when you earn).
    """
    imports: dict[datetime, tuple[Interval, int]] = {}
    exports: dict[datetime, tuple[Interval, int]] = {}
    for item in intervals or []:
        if not isinstance(item, dict):
            continue
        rank = _TYPE_RANK.get(item.get("type"), 0)
        if "perKwh" in item:  # raw Amber API
            start = parse_time(item.get("startTime"))
            end = parse_time(item.get("endTime"))
            price = item.get("perKwh")
            advanced = item.get("advancedPrice")
            if item.get("type") == "ForecastInterval" and isinstance(advanced, dict):
                price = advanced.get("predicted", price)
                if item.get("spikeStatus") in ("potential", "spike"):
                    # Plan on the dear end of a flagged spike: the high import
                    # price, and the low (most negative, best-paid) feed-in.
                    edge = "low" if item.get("channelType") == "feedIn" else "high"
                    price = advanced.get(edge, price)
            if price is None:
                continue
            price = float(price) / 100
            channel = item.get("channelType")
            if channel == "feedIn":
                price = -price
        elif "per_kwh" in item:  # HA Amber integration attribute
            start = parse_time(item.get("start_time"))
            end = parse_time(item.get("end_time"))
            price = item.get("advanced_price_predicted")
            if price is None:
                price = item.get("per_kwh")
            if price is None:
                continue
            price = float(price)
            channel = item.get("_channel", "general")
        else:
            continue
        if start is None or end is None or end <= start:
            continue
        # Amber starts are one second after the boundary (02:00:01-02:30:00).
        start = start.replace(second=0, microsecond=0)
        target = exports if channel == "feedIn" else imports
        # Prefer the shortest interval for a start time (5-minute actuals beat
        # the 30-minute forecast they sit inside), and at the same length the
        # live price over Amber's forecast of it.
        existing = target.get(start)
        if existing is None:
            target[start] = (Interval(start, end, price), rank)
            continue
        old, old_rank = existing
        if (end - start, -rank) < (old.end - old.start, -old_rank):
            target[start] = (Interval(start, end, price), rank)

    def ordered(found: dict[datetime, tuple[Interval, int]]) -> list[Interval]:
        return sorted((iv for iv, _ in found.values()), key=lambda i: i.start)

    return ordered(imports), ordered(exports)


def parse_series(items: list[dict], time_key: str = "time", value_key: str = "value", default_minutes: int = 30) -> list[Interval]:
    """Parse [{time, value}, ...] where each point lasts until the next one.

    This is the Amber Express "forecast" attribute: 5-minute points first,
    then 30-minute points, values in $/kWh.
    """
    points = []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        start = parse_time(item.get(time_key))
        value = item.get(value_key)
        if start is None or value is None:
            continue
        try:
            points.append((start.replace(second=0, microsecond=0), float(value)))
        except (TypeError, ValueError):
            continue
    points.sort()
    out = []
    for i, (start, value) in enumerate(points):
        end = start + timedelta(minutes=default_minutes)
        if i + 1 < len(points) and points[i + 1][0] > start:
            end = min(end, points[i + 1][0])
        out.append(Interval(start, end, value))
    return out


def parse_solar(periods: list[dict], key: str = "pv_estimate") -> list[Interval]:
    """Parse Solcast periods (API or HA integration shape) into kW intervals."""
    out = []
    for item in periods or []:
        if not isinstance(item, dict):
            continue
        kw = item.get(key, item.get("pv_estimate"))
        if kw is None:
            continue
        length = _parse_duration(item.get("period")) or timedelta(minutes=30)
        start = parse_time(item.get("period_start"))
        end = parse_time(item.get("period_end"))
        if start is None and end is not None:
            start = end - length
        if end is None and start is not None:
            end = start + length
        if start is None or end <= start:
            continue
        out.append(Interval(start, end, float(kw)))
    out.sort(key=lambda i: i.start)
    return out


def average_over(intervals: list[Interval], start: datetime, end: datetime) -> float | None:
    """Time-weighted mean of the intervals overlapping [start, end)."""
    total = covered = 0.0
    for iv in intervals:
        if iv.end <= start:
            continue
        if iv.start >= end:
            break
        overlap = (min(iv.end, end) - max(iv.start, start)).total_seconds()
        if overlap > 0:
            total += iv.value * overlap
            covered += overlap
    if covered <= 0:
        return None
    return total / covered


def _dedupe(intervals: list[Interval]) -> list[Interval]:
    """Remove overlaps, letting shorter intervals (5-minute actuals) win."""
    taken: list[Interval] = []
    for iv in sorted(intervals, key=lambda i: i.end - i.start):
        pieces = [(iv.start, iv.end)]
        for t in taken:
            nxt = []
            for a, b in pieces:
                if t.end <= a or t.start >= b:
                    nxt.append((a, b))
                    continue
                if a < t.start:
                    nxt.append((a, t.start))
                if t.end < b:
                    nxt.append((t.end, b))
            pieces = nxt
        taken += [Interval(a, b, iv.value) for a, b in pieces if b > a]
    return sorted(taken, key=lambda i: i.start)


def load_profile_kw(profile: list[float], when: datetime) -> float:
    """Look up a 48-bin (half-hourly) load profile at a local time."""
    if not profile:
        return 0.0
    bins = len(profile)
    idx = int((when.hour * 60 + when.minute) / (1440 / bins)) % bins
    return profile[idx]


def build_slots(
    now: datetime,
    imports: list[Interval],
    exports: list[Interval],
    solar: list[Interval],
    load_profile: list[float],
    tz,
    slot_minutes: int = 30,
    horizon_hours: float = 40,
    min_first_minutes: int = 5,
    solar_high: list[Interval] | None = None,
) -> list[Slot]:
    """Build slots from now until the end of the price forecast.

    The first slot runs from now to the end of the current 5-minute price (or
    the next slot boundary), so the plan always describes the present moment.
    """
    imports = _dedupe(imports)
    exports = _dedupe(exports)
    solar_high = solar_high or None
    if not imports:
        return []
    horizon_end = min(imports[-1].end, now + timedelta(hours=horizon_hours))
    step = timedelta(minutes=slot_minutes)
    local_now = now.astimezone(tz)

    def next_boundary(t: datetime) -> datetime:
        midnight = t.replace(hour=0, minute=0, second=0, microsecond=0)
        return midnight + step * (int((t - midnight) / step) + 1)

    boundary = next_boundary(local_now)
    if (boundary - local_now) < timedelta(minutes=min_first_minutes):
        boundary += step
    # The live 5-minute price gets a slot of its own, so a spike isn't diluted
    # across the half hour.
    current = [
        i.end
        for i in imports + exports
        if i.start <= now < i.end and i.end - i.start <= timedelta(minutes=10) and i.end - now >= timedelta(seconds=30)
    ]
    if current:
        boundary = min(min(current).astimezone(tz), boundary)
    slots = []
    start = local_now
    while start < horizon_end:
        end = min(boundary, horizon_end)
        imp = average_over(imports, start, end)
        if imp is None:
            break
        exp = average_over(exports, start, end)
        sol = average_over(solar, start, end)
        high = average_over(solar_high, start, end) if solar_high else None
        mid = start + (end - start) / 2
        slots.append(
            Slot(
                start=start,
                hours=(end - start).total_seconds() / 3600,
                import_price=round(imp, 5),
                export_price=round(exp if exp is not None else 0.0, 5),
                solar_kw=round(max(sol or 0.0, 0.0), 3),
                load_kw=round(load_profile_kw(load_profile, mid.astimezone(tz)), 3),
                solar_high_kw=None if solar_high is None else round(max(high or 0.0, 0.0), 3),
            )
        )
        start, boundary = end, next_boundary(end)
    return slots


def apply_live_solar(
    slots: list[Slot], live_kw: float | None, half_life_hours: float = 2.0, max_factor: float = 2.5, only_up: bool = False
) -> None:
    """Start the solar forecasts from what the panels are doing now.

    The first slot takes the live output. Later slots on the same day are
    scaled by how far the live output is above or below each forecast now,
    fading back to the forecast with the given half-life. With only_up (the
    panels may be throttled, so a low reading means nothing), the forecasts
    are only ever raised.
    """
    if not slots or live_kw is None or live_kw < 0:
        return
    first = slots[0]
    day = first.start.date()

    def factor(forecast_now: float | None) -> float:
        if forecast_now is None or forecast_now < 0.3:
            return 1.0  # sun barely up: the ratio means little
        f = min(max(live_kw / forecast_now, 1 / max_factor), max_factor)
        return max(f, 1.0) if only_up else f

    f_low = factor(first.solar_kw)
    f_high = factor(first.solar_high_kw)
    for slot in slots[1:]:
        if slot.start.date() != day:
            break
        hours = (slot.start - first.start).total_seconds() / 3600
        fade = 0.5 ** (hours / half_life_hours)
        slot.solar_kw = round(slot.solar_kw * (1 + (f_low - 1) * fade), 3)
        if slot.solar_high_kw is not None:
            slot.solar_high_kw = round(slot.solar_high_kw * (1 + (f_high - 1) * fade), 3)
    if not only_up or live_kw > first.solar_kw:
        first.solar_kw = round(live_kw, 3)
    if first.solar_high_kw is not None and (not only_up or live_kw > first.solar_high_kw):
        first.solar_high_kw = round(live_kw, 3)


def deadlines(now: datetime, tz, hour: int, minute: int, days: int = 3) -> list[datetime]:
    """Upcoming local deadline times (the start of the evening peak)."""
    local = now.astimezone(tz)
    out = []
    for d in range(days):
        dl = (local + timedelta(days=d)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        if dl > local:
            out.append(dl)
    return out


def profile_from_changes(
    changes: list[tuple[datetime, float | None]], end: datetime, tz, bins: int = 48, default: float = 1.0
) -> list[float]:
    """Time-weighted time-of-day profile from state changes.

    Each value holds until the next change; None marks a gap (unavailable).
    """
    sums = [0.0] * bins
    weights = [0.0] * bins
    bin_len = timedelta(minutes=1440 // bins)
    changes = sorted(changes, key=lambda c: c[0])
    for i, (start, value) in enumerate(changes):
        if value is None:
            continue
        stop = changes[i + 1][0] if i + 1 < len(changes) else end
        t = start
        while t < stop:
            local = t.astimezone(tz)
            idx = int((local.hour * 60 + local.minute) / (1440 / bins)) % bins
            bin_start = local.replace(second=0, microsecond=0) - timedelta(minutes=local.minute % (1440 // bins))
            seg_end = min(stop, bin_start + bin_len)
            secs = (seg_end - t).total_seconds()
            if secs <= 0:
                break
            sums[idx] += value * secs
            weights[idx] += secs
            t = seg_end
    total = sum(weights)
    overall = sum(sums) / total if total else default
    return [round(sums[i] / weights[i], 3) if weights[i] else round(overall, 3) for i in range(bins)]


def profile_from_samples(samples: list[tuple[datetime, float]], tz, bins: int = 48, default: float = 1.0) -> list[float]:
    """Average (time, kW) samples into a time-of-day profile."""
    sums = [0.0] * bins
    counts = [0] * bins
    for when, kw in samples:
        local = when.astimezone(tz)
        idx = int((local.hour * 60 + local.minute) / (1440 / bins)) % bins
        sums[idx] += kw
        counts[idx] += 1
    overall = sum(sums) / sum(counts) if sum(counts) else default
    return [round(sums[i] / counts[i], 3) if counts[i] else round(overall, 3) for i in range(bins)]


# Weather conditions (Home Assistant's standard set) that mean a thunderstorm.
STORM_CONDITIONS = {"lightning", "lightning-rainy"}
_STORM_WORDS = re.compile(r"\b(thunder\w*|storms?)\b", re.IGNORECASE)
# Forecast text fields that some weather integrations (BOM among them) add.
_TEXT_KEYS = ("short_text", "extended_text", "short_description", "detailed_description", "summary", "description")


def storm_days(forecast: list[dict], tz, min_chance: float = 0.0) -> dict:
    """Local dates whose daily forecast has a thunderstorm, with the reason.

    A day counts when its condition is a thunderstorm one or its forecast text
    mentions storms or thunder, and its chance of rain (when given) is at
    least `min_chance` percent.
    """
    days = {}
    for item in forecast or []:
        when = parse_time(item.get("datetime"))
        if when is None:
            continue
        day = when.astimezone(tz).date()
        reasons = []
        condition = str(item.get("condition") or "")
        if condition in STORM_CONDITIONS:
            reasons.append(condition)
        for key in _TEXT_KEYS:
            text = item.get(key)
            if isinstance(text, str) and _STORM_WORDS.search(text):
                reasons.append(text.strip())
                break
        if not reasons:
            continue
        chance = item.get("precipitation_probability")
        if chance is not None and min_chance > 0:
            try:
                if float(chance) < min_chance:
                    continue
            except (TypeError, ValueError):
                pass
            reasons.append(f"{float(chance):g}% chance of rain")
        days.setdefault(day, "; ".join(reasons))
    return days


def storm_warning(warnings) -> str | None:
    """The title of the first thunderstorm warning in a BOM warnings list, or None."""
    for item in warnings or []:
        if not isinstance(item, dict):
            continue
        text = " ".join(str(item.get(k) or "") for k in ("type", "title", "short_title", "phase"))
        if _STORM_WORDS.search(text.replace("_", " ")):
            return str(item.get("title") or item.get("short_title") or item.get("type") or "storm warning")
    return None


# Keep the battery from this long before the day's first storm hour.
STORM_LEAD = timedelta(hours=1)
# With no storm hour in the hourly forecast, keep it from midday (Queensland
# storms mostly come in the afternoon).
STORM_DEFAULT_FROM = (12, 0)


def _local_time(value, tz) -> datetime | None:
    """A forecast time; one without a time zone (BOM's hourly) is local time."""
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return dt.replace(tzinfo=tz) if dt.tzinfo is None else dt.astimezone(tz)


def storm_backup_from(days, hourly: list[dict] | None, tz, now: datetime, now_days=()) -> dict:
    """When the battery starts being kept on each storm day.

    An hour before the day's first storm hour in the hourly forecast, or midday
    when it shows none; straight away for a day in `now_days` (a warning is out).
    """
    first: dict = {}
    for item in hourly or []:
        when = _local_time(item.get("datetime"), tz)
        if when is None or str(item.get("condition") or "") not in STORM_CONDITIONS:
            continue
        if when.date() not in first or when < first[when.date()]:
            first[when.date()] = when
    out = {}
    for day in days:
        midnight = datetime(day.year, day.month, day.day, tzinfo=tz)
        if day in now_days:
            start = now.astimezone(tz)
        elif day in first:
            start = first[day] - STORM_LEAD
        else:
            start = midnight.replace(hour=STORM_DEFAULT_FROM[0], minute=STORM_DEFAULT_FROM[1])
        out[day] = max(start, midnight)
    return out


def mark_storm_slots(slots: list[Slot], days, tz, backup_from: dict | None = None) -> None:
    """Flag the slots on a storm day (no selling) and those from its backup time on.

    Without backup times, the battery is kept all day.
    """
    for slot in slots:
        day = slot.start.astimezone(tz).date()
        slot.storm = day in days
        start = (backup_from or {}).get(day)
        end = slot.start + timedelta(hours=slot.hours)
        slot.backup = slot.storm and (start is None or end > start)
