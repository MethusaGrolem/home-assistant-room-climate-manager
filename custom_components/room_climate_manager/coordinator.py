"""Room thermostat coordination and setpoint handling."""

from __future__ import annotations

from datetime import datetime, time, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.util import dt as dt_util

from .const import (
    CONF_APARTMENT_DAY_TEMP,
    CONF_APARTMENT_NIGHT_TEMP,
    CONF_AWAY_TEMP,
    CONF_CLIMATE_ENTITY,
    CONF_DAY_START,
    CONF_NIGHT_START,
    CONF_PRESENCE_ENTITY,
    CONF_ROOM_DAY_TEMP,
    CONF_ROOM_NAME,
    CONF_ROOM_NIGHT_TEMP,
    CONF_WINDOW_OPEN_TEMP,
    CONF_WINDOW_SENSORS,
)

_LOGGER = logging.getLogger(__name__)
UPDATE_INTERVAL = timedelta(seconds=30)


def _parse_time(value: Any) -> time:
    """Parse a time selector value into a timezone-free time."""
    if isinstance(value, time):
        return value.replace(tzinfo=None)
    return time.fromisoformat(str(value))


def _is_day(now: datetime, day_start: time, night_start: time) -> bool:
    """Return whether local time falls within the configured day period."""
    current = now.time().replace(tzinfo=None)
    if day_start < night_start:
        return day_start <= current < night_start
    return current >= day_start or current < night_start


class RoomClimateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Apply the desired temperature to one room's thermostat."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.settings = {**entry.data, **entry.options}
        self.hass = hass
        super().__init__(
            hass,
            _LOGGER,
            name=f"Room Climate Manager {self.settings[CONF_ROOM_NAME]}",
            update_interval=UPDATE_INTERVAL,
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Calculate and, when needed, apply the current setpoint."""
        settings = self.settings
        climate_entity = settings[CONF_CLIMATE_ENTITY]
        climate_state = self.hass.states.get(climate_entity)
        if climate_state is None or climate_state.state in ("unavailable", "unknown"):
            return {
                "status": "Thermostat unavailable",
                "thermostat": climate_entity,
                "target_temperature": None,
                "window_open": False,
                "occupied": None,
                "period": None,
            }

        window_open = any(
            (state := self.hass.states.get(entity)) is not None
            and state.state == "on"
            for entity in settings.get(CONF_WINDOW_SENSORS, [])
        )
        presence_entity = settings.get(CONF_PRESENCE_ENTITY)
        presence_state = (
            self.hass.states.get(presence_entity) if presence_entity else None
        )
        occupied = presence_entity is None or presence_state is None
        if presence_state is not None:
            presence_value = presence_state.state.lower()
            occupied = presence_value not in ("not_home", "off", "false")

        now = dt_util.now()
        is_day = _is_day(
            now,
            _parse_time(settings[CONF_DAY_START]),
            _parse_time(settings[CONF_NIGHT_START]),
        )
        period = "day" if is_day else "night"

        if window_open:
            target = settings[CONF_WINDOW_OPEN_TEMP]
            reason = "window open"
        elif not occupied:
            target = settings[CONF_AWAY_TEMP]
            reason = "away"
        elif is_day:
            target = settings.get(
                CONF_ROOM_DAY_TEMP, settings[CONF_APARTMENT_DAY_TEMP]
            )
            reason = "day"
        else:
            target = settings.get(
                CONF_ROOM_NIGHT_TEMP, settings[CONF_APARTMENT_NIGHT_TEMP]
            )
            reason = "night"

        attributes = climate_state.attributes
        minimum = attributes.get("min_temp")
        maximum = attributes.get("max_temp")
        if isinstance(minimum, (int, float)):
            target = max(target, minimum)
        if isinstance(maximum, (int, float)):
            target = min(target, maximum)
        target = round(float(target), 1)

        current_target = attributes.get("temperature")
        if (
            not isinstance(current_target, (int, float))
            or abs(float(current_target) - target) >= 0.1
        ):
            try:
                await self.hass.services.async_call(
                    "climate",
                    "set_temperature",
                    {"entity_id": climate_entity, "temperature": target},
                    blocking=True,
                )
            except HomeAssistantError as err:
                raise UpdateFailed(
                    f"Could not set {climate_entity} to {target} °C"
                ) from err

        return {
            "status": f"{reason}: {target:g} °C",
            "thermostat": climate_entity,
            "target_temperature": target,
            "window_open": window_open,
            "occupied": occupied,
            "period": period,
        }
