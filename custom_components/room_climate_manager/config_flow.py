"""Config flow for Room Climate Manager."""

from __future__ import annotations

from datetime import time
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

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
    DEFAULTS,
    DOMAIN,
)

GLOBAL_SETTINGS = (
    CONF_APARTMENT_DAY_TEMP,
    CONF_APARTMENT_NIGHT_TEMP,
    CONF_AWAY_TEMP,
    CONF_WINDOW_OPEN_TEMP,
    CONF_DAY_START,
    CONF_NIGHT_START,
    CONF_PRESENCE_ENTITY,
)


def _temperature_selector() -> selector.NumberSelector:
    """Return a selector for room temperatures in Celsius."""
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=5,
            max=35,
            step=0.5,
            unit_of_measurement="°C",
            mode=selector.NumberSelectorMode.BOX,
        )
    )


def _room_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    """Build the setup/options form."""
    values = defaults or {}
    climate_marker = (
        vol.Required(CONF_CLIMATE_ENTITY, default=values[CONF_CLIMATE_ENTITY])
        if CONF_CLIMATE_ENTITY in values
        else vol.Required(CONF_CLIMATE_ENTITY)
    )
    presence_marker = (
        vol.Optional(CONF_PRESENCE_ENTITY, default=values[CONF_PRESENCE_ENTITY])
        if CONF_PRESENCE_ENTITY in values
        else vol.Optional(CONF_PRESENCE_ENTITY)
    )
    room_day_marker = (
        vol.Optional(CONF_ROOM_DAY_TEMP, default=values[CONF_ROOM_DAY_TEMP])
        if CONF_ROOM_DAY_TEMP in values
        else vol.Optional(CONF_ROOM_DAY_TEMP)
    )
    room_night_marker = (
        vol.Optional(CONF_ROOM_NIGHT_TEMP, default=values[CONF_ROOM_NIGHT_TEMP])
        if CONF_ROOM_NIGHT_TEMP in values
        else vol.Optional(CONF_ROOM_NIGHT_TEMP)
    )
    schema: dict[vol.Marker, Any] = {
        vol.Required(CONF_ROOM_NAME, default=values.get(CONF_ROOM_NAME, "")): str,
        climate_marker: (
            selector.EntitySelector(
                selector.EntitySelectorConfig(domain="climate")
            )
        ),
        vol.Required(
            CONF_WINDOW_SENSORS, default=values.get(CONF_WINDOW_SENSORS, [])
        ): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="binary_sensor", multiple=True)
        ),
        presence_marker: selector.EntitySelector(
            selector.EntitySelectorConfig(
                domain=["person", "device_tracker", "binary_sensor"]
            )
        ),
        vol.Required(
            CONF_APARTMENT_DAY_TEMP,
            default=values.get(
                CONF_APARTMENT_DAY_TEMP, DEFAULTS[CONF_APARTMENT_DAY_TEMP]
            ),
        ): _temperature_selector(),
        vol.Required(
            CONF_APARTMENT_NIGHT_TEMP,
            default=values.get(
                CONF_APARTMENT_NIGHT_TEMP, DEFAULTS[CONF_APARTMENT_NIGHT_TEMP]
            ),
        ): _temperature_selector(),
        room_day_marker: _temperature_selector(),
        room_night_marker: _temperature_selector(),
        vol.Required(
            CONF_AWAY_TEMP, default=values.get(CONF_AWAY_TEMP, DEFAULTS[CONF_AWAY_TEMP])
        ): _temperature_selector(),
        vol.Required(
            CONF_WINDOW_OPEN_TEMP,
            default=values.get(
                CONF_WINDOW_OPEN_TEMP, DEFAULTS[CONF_WINDOW_OPEN_TEMP]
            ),
        ): _temperature_selector(),
        vol.Required(
            CONF_DAY_START, default=values.get(CONF_DAY_START, DEFAULTS[CONF_DAY_START])
        ): selector.TimeSelector(),
        vol.Required(
            CONF_NIGHT_START,
            default=values.get(CONF_NIGHT_START, DEFAULTS[CONF_NIGHT_START]),
        ): selector.TimeSelector(),
    }

    return vol.Schema(schema)


class RoomClimateConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure one room and its thermostat."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Set up a room."""
        existing_entries = self.hass.config_entries.async_entries(DOMAIN)
        defaults = (
            {**existing_entries[0].data, **existing_entries[0].options}
            if existing_entries
            else None
        )
        if user_input is not None:
            if _time_value(user_input[CONF_DAY_START]) == _time_value(
                user_input[CONF_NIGHT_START]
            ):
                return self.async_show_form(
                    step_id="user",
                    data_schema=_room_schema(),
                    errors={"base": "same_schedule_time"},
                )
            await self.async_set_unique_id(user_input[CONF_CLIMATE_ENTITY])
            self._abort_if_unique_id_configured()
            global_settings = _global_settings(user_input)
            await _async_sync_global_settings(
                self.hass, global_settings, excluded_entry_id=None
            )
            return self.async_create_entry(
                title=user_input[CONF_ROOM_NAME],
                data={**user_input, **global_settings},
            )

        return self.async_show_form(
            step_id="user", data_schema=_room_schema(defaults)
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> RoomClimateOptionsFlow:
        """Create the options flow."""
        return RoomClimateOptionsFlow(config_entry)


class RoomClimateOptionsFlow(config_entries.OptionsFlow):
    """Update a room's configuration."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Edit room settings."""
        if user_input is not None:
            if _time_value(user_input[CONF_DAY_START]) == _time_value(
                user_input[CONF_NIGHT_START]
            ):
                current = {**self.config_entry.data, **self.config_entry.options}
                return self.async_show_form(
                    step_id="init",
                    data_schema=_room_schema(current),
                    errors={"base": "same_schedule_time"},
                )
            global_settings = _global_settings(user_input)
            await _async_sync_global_settings(
                self.hass, global_settings, self.config_entry.entry_id
            )
            user_input.update(global_settings)
            self.hass.config_entries.async_update_entry(
                self.config_entry, title=user_input[CONF_ROOM_NAME]
            )
            return self.async_create_entry(title="", data=user_input)

        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init", data_schema=_room_schema(current)
        )


def _time_value(value: Any) -> time:
    """Normalize a time selector value for schedule validation."""
    if isinstance(value, time):
        return value.replace(tzinfo=None)
    return time.fromisoformat(str(value))


def _global_settings(values: dict[str, Any]) -> dict[str, Any]:
    """Extract shared apartment defaults from a room form."""
    return {key: values.get(key) for key in GLOBAL_SETTINGS}


async def _async_sync_global_settings(
    hass: HomeAssistant, values: dict[str, Any], excluded_entry_id: str | None
) -> None:
    """Keep the apartment defaults consistent across room entries."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.entry_id == excluded_entry_id:
            continue
        options = {**entry.options, **values}
        if options != entry.options:
            hass.config_entries.async_update_entry(entry, options=options)
