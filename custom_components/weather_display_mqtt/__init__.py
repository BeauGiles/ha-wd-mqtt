"""Weather Display MQTT."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.event import async_track_time_interval

from .const import CONF_PREFIX
from .station import Station

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SENSOR, Platform.WEATHER]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one Weather Display station."""
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("MQTT is not available")

    station = entry.runtime_data = Station(entry.data[CONF_PREFIX])
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # After the platforms, so that they miss nothing.
    entry.async_on_unload(
        async_track_time_interval(hass, station.tick, timedelta(seconds=30))
    )
    entry.async_on_unload(
        await mqtt.async_subscribe(hass, f"{station.prefix}/#", station.received)
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a station."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
