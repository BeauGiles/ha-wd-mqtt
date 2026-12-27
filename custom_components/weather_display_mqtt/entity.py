"""Shared by the sensor and weather platforms."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.helpers.device_registry import DeviceInfo

from .const import CONF_STATION_ID, DOMAIN


def device_info(entry: ConfigEntry) -> DeviceInfo:
    """The one device every entity of a station belongs to."""
    station = entry.data.get(CONF_STATION_ID)
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        manufacturer="Weather Display",
        name=" ".join(filter(None, (entry.data[CONF_NAME], station))),
        serial_number=station or None,
    )
