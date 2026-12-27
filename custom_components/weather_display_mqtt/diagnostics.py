"""Download the latest message on each topic, to trace a wrong value."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant

from .const import CONF_STATION_ID

# The station's ID and name say where it is. "station" is also a topic.
TO_REDACT = {CONF_STATION_ID, CONF_NAME, "station"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return the settings and what has been received since the last restart."""
    return {
        "settings": async_redact_data(dict(entry.data), TO_REDACT),
        "messages": async_redact_data(dict(sorted(entry.runtime_data.messages.items())), TO_REDACT),
    }
