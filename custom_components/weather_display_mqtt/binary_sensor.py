"""Whether Weather Display is still sending, and whether it is raining."""

from __future__ import annotations

import time

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import parser
from .const import CONF_STATION_ID, DOMAIN, EXPIRE_AFTER, RAIN_HOLD
from .entity import device_info

# Daily rain. Rain rate fades long after the rain stops, so it isn't used.
RAIN_TOPIC = "rain_day"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the sensors and keep them up to date."""
    sensor = ReceivingData(entry)
    async_add_entities([sensor])

    raining: Raining | None = None

    @callback
    def add_raining() -> None:
        nonlocal raining
        raining = Raining(entry)
        async_add_entities([raining])

    # Seen before a restart, so it comes back straight away.
    registry = er.async_get(hass)
    unique_id = f"{entry.entry_id}_raining"
    if registry.async_get_entity_id("binary_sensor", DOMAIN, unique_id):
        add_raining()

    @callback
    def received(topic: str, text: str) -> None:
        sensor.heard()
        if topic == RAIN_TOPIC and (total := parser.number(text)) is not None:
            if raining is None:
                add_raining()
            raining.daily_rain(total)

    @callback
    def check() -> None:
        sensor.check()
        if raining is not None:
            raining.check()

    entry.runtime_data.listeners.append(received)
    entry.runtime_data.tickers.append(check)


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


class Raining(BinarySensorEntity):
    """On from when daily rain goes up until it has been still for a while."""

    _attr_has_entity_name = True
    _attr_name = "Raining"
    _attr_should_poll = False
    _attr_device_class = BinarySensorDeviceClass.MOISTURE

    def __init__(self, entry: ConfigEntry) -> None:
        self._attr_unique_id = f"{entry.entry_id}_raining"
        self._attr_device_info = device_info(entry)
        self._attr_available = False
        self._attr_is_on = False
        self._total: float | None = None
        self._heard = 0.0
        self._rained = 0.0
        if station := entry.data.get(CONF_STATION_ID):
            self.entity_id = f"binary_sensor.{station.lower()}_raining"

    @callback
    def daily_rain(self, total: float) -> None:
        """A daily rain total arrived."""
        now = time.monotonic()
        # After a gap the rise could be hours old, so start from here.
        if now - self._heard >= EXPIRE_AFTER:
            self._total = None
        before = (self._attr_available, self._attr_is_on)
        # A fall is the midnight reset.
        if self._total is not None and total > self._total:
            self._rained = now
            self._attr_is_on = True
        self._total = total
        self._heard = now
        self._attr_available = True
        self._write_if_changed(before)

    @callback
    def check(self) -> None:
        """Turn off once the rain stops, or go unavailable without data."""
        now = time.monotonic()
        before = (self._attr_available, self._attr_is_on)
        if self._attr_is_on and now - self._rained >= RAIN_HOLD:
            self._attr_is_on = False
        if now - self._heard >= EXPIRE_AFTER:
            self._attr_available = False
        self._write_if_changed(before)

    @callback
    def _write_if_changed(self, before: tuple[bool, bool]) -> None:
        if self.hass is not None and before != (
            self._attr_available,
            self._attr_is_on,
        ):
            self.async_write_ha_state()
