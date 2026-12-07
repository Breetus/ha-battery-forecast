"""On while the plan is being blocked (after the alert delay)."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from .const import DOMAIN
from .entity import PlannerEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PlanBlocked(c), StormBackup(c)])


class PlanBlocked(PlannerEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:alert-octagon-outline"

    def __init__(self, c):
        super().__init__(c, "plan_blocked", "Plan blocked")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.blocked())

    @property
    def extra_state_attributes(self):
        return {"incidents": self.coordinator.incidents()}


class StormBackup(PlannerEntity, BinarySensorEntity):
    """On while today is a storm backup day: no selling, battery kept at the storm reserve."""

    _attr_icon = "mdi:weather-lightning"

    def __init__(self, c):
        super().__init__(c, "storm_backup_active", "Storm backup active")

    @property
    def is_on(self) -> bool:
        return bool((self.coordinator.data or {}).get("storm_now"))

    @property
    def extra_state_attributes(self):
        d = self.coordinator.data or {}
        return {
            "storm_days": d.get("storm_days") or {},
            "backup_from": d.get("storm_backup_from") or {},
            "reserve_pct": d.get("storm_reserve_pct"),
            "weather_entity": d.get("storm_source"),
            "forecast_error": d.get("storm_error"),
        }
