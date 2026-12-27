"""A button to delete sensors Weather Display no longer sends."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_STATION_ID
from .entity import device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the button."""
    async_add_entities([RemoveUnused(entry)])


class RemoveUnused(ButtonEntity):
    """Delete the unavailable sensors. They return if their topics do."""

    _attr_has_entity_name = True
    _attr_name = "Remove Unused Sensors"
    _attr_icon = "mdi:broom"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry: ConfigEntry) -> None:
        self._station = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_remove_unused"
        self._attr_device_info = device_info(entry)
        if station := entry.data.get(CONF_STATION_ID):
            self.entity_id = f"button.{station.lower()}_remove_unused_sensors"

    async def async_press(self) -> None:
        """Remove them."""
        self._station.remove_unused()
