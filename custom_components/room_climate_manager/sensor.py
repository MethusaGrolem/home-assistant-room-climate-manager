"""Status sensor for a managed room."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_ROOM_NAME
from .coordinator import RoomClimateCoordinator


@dataclass(frozen=True, kw_only=True)
class RoomSensorDescription(SensorEntityDescription):
    """Description of a room status sensor."""

    value_fn: Callable[[dict[str, Any]], str | float | None]


SENSORS = (
    RoomSensorDescription(
        key="status",
        name="Climate status",
        icon="mdi:thermostat",
        value_fn=lambda data: data.get("status"),
    ),
    RoomSensorDescription(
        key="target_temperature",
        name="Managed target temperature",
        native_unit_of_measurement="°C",
        icon="mdi:thermometer",
        value_fn=lambda data: data.get("target_temperature"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up room status sensors."""
    coordinator: RoomClimateCoordinator = hass.data["room_climate_manager"][
        entry.entry_id
    ]
    async_add_entities(
        RoomClimateSensor(coordinator, entry, description)
        for description in SENSORS
    )


class RoomClimateSensor(
    CoordinatorEntity[RoomClimateCoordinator], SensorEntity
):
    """Expose the current room control status."""

    entity_description: RoomSensorDescription

    def __init__(
        self,
        coordinator: RoomClimateCoordinator,
        entry: ConfigEntry,
        description: RoomSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        room_name = entry.options.get(CONF_ROOM_NAME, entry.data[CONF_ROOM_NAME])
        self._attr_name = f"{room_name} {description.name}"
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"

    @property
    def native_value(self) -> str | float | None:
        """Return the selected coordinator value."""
        return self.entity_description.value_fn(self.coordinator.data or {})

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return useful room state details."""
        data = self.coordinator.data or {}
        return {
            "thermostat": data.get("thermostat"),
            "window_open": data.get("window_open"),
            "occupied": data.get("occupied"),
            "period": data.get("period"),
        }
