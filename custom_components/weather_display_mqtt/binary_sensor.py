"""Whether Weather Display is still sending."""

from __future__ import annotations

from datetime import timedelta
import time

from homeassistant.components import mqtt
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval

from . import parser
from .const import CONF_PREFIX, CONF_STATION_ID, EXPIRE_AFTER
from .entity import device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the sensor and keep it up to date."""
    sensor = ReceivingData(entry)
    async_add_entities([sensor])

    @callback
    def received(msg: mqtt.ReceiveMessage) -> None:
        if parser.unwrap(msg.payload) is not None:
            sensor.heard()

    @callback
    def check(_now) -> None:
        sensor.check()

    entry.async_on_unload(
        async_track_time_interval(hass, check, timedelta(seconds=30))
    )
    entry.async_on_unload(
        await mqtt.async_subscribe(hass, f"{entry.data[CONF_PREFIX]}/#", received)
    )


class ReceivingData(BinarySensorEntity):
    """On while messages arrive. Unknown at first, so a restart is not an outage."""

    _attr_has_entity_name = True
    _attr_name = "Receiving Data"
    _attr_should_poll = False
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry: ConfigEntry) -> None:
        self._attr_unique_id = f"{entry.entry_id}_receiving_data"
        self._attr_device_info = device_info(entry)
        self._attr_is_on = None
        self._heard = time.monotonic()
        if station := entry.data.get(CONF_STATION_ID):
            self.entity_id = f"binary_sensor.{station.lower()}_receiving_data"

    @callback
    def heard(self) -> None:
        """A message arrived."""
        self._heard = time.monotonic()
        self._set(True)

    @callback
    def check(self) -> None:
        """Turn off after too long without a message."""
        if time.monotonic() - self._heard >= EXPIRE_AFTER:
            self._set(False)

    @callback
    def _set(self, on: bool) -> None:
        if self._attr_is_on is on:
            return
        self._attr_is_on = on
        if self.hass is not None:
            self.async_write_ha_state()
