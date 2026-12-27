"""Weather Display MQTT."""

from __future__ import annotations

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.util import dt as dt_util

from .const import CONF_PREFIX

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR, Platform.WEATHER]
# Topics kept for diagnostics.
MAX_TOPICS = 200


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one Weather Display station."""
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("MQTT is not available")

    prefix = entry.data[CONF_PREFIX]
    messages: dict[str, dict[str, str]] = {}
    entry.runtime_data = messages

    @callback
    def record(msg: mqtt.ReceiveMessage) -> None:
        topic = msg.topic[len(prefix) + 1 :]
        if topic in messages or len(messages) < MAX_TOPICS:
            messages[topic] = {
                "payload": msg.payload[:255],
                "received": dt_util.now().isoformat(timespec="seconds"),
            }

    entry.async_on_unload(await mqtt.async_subscribe(hass, f"{prefix}/#", record))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a station."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
