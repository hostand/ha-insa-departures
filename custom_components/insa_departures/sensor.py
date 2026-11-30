"""Sensor: the next departure of the stop (timestamp), with the following ones as attributes."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import InsaConfigEntry
from .const import CONF_STOP_ID, CONF_STOP_NAME, DOMAIN
from .coordinator import InsaCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: InsaConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([NextDepartureSensor(entry.runtime_data)])


class NextDepartureSensor(CoordinatorEntity[InsaCoordinator], SensorEntity):
    """State: when the next (not cancelled) departure leaves, real-time when known."""

    _attr_has_entity_name = True
    _attr_translation_key = "next_departure"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: InsaCoordinator) -> None:
        super().__init__(coordinator)
        entry = coordinator.entry
        stop_id = entry.data[CONF_STOP_ID]
        self._attr_unique_id = f"{entry.entry_id}_next_departure"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, stop_id)},
            name=entry.data[CONF_STOP_NAME],
            manufacturer="INSA (NASA GmbH)",
            model="Departure board",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://www.insa.de/fahrplanauskunft/insa-fahrplanauskunft",
        )

    # icon follows the next departure: train (also S-Bahn), bus, tram; a bus stop when nothing leaves in the next 12 h
    _ICONS = {"train": "mdi:train", "bus": "mdi:bus", "tram": "mdi:tram", "other": "mdi:transit-connection-variant"}

    @property
    def icon(self) -> str:
        nxt = self._next()
        return self._ICONS.get(nxt.mode, "mdi:transit-connection-variant") if nxt else "mdi:bus-stop"

    def _next(self):
        return next((d for d in self.coordinator.data or [] if not d.cancelled), None)

    @property
    def native_value(self):
        nxt = self._next()
        return nxt.expected if nxt else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        nxt = self._next()
        return {
            "stop": self.coordinator.entry.data[CONF_STOP_NAME],
            "line": nxt.line if nxt else None,
            "name": nxt.name if nxt else None,
            "mode": nxt.mode if nxt else None,
            "direction": nxt.direction if nxt else None,
            "platform": nxt.platform if nxt else None,
            "delay": nxt.delay if nxt else None,
            "scheduled": nxt.scheduled.isoformat() if nxt else None,
            "from_stop": nxt.from_stop if nxt else None,
            "departures": [d.as_dict() for d in self.coordinator.data or []],
            "attribution": "Data: INSA / NASA GmbH",
        }
