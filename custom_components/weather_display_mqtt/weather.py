"""A weather entity showing the station's current conditions."""

from __future__ import annotations

from datetime import timedelta
import time

from homeassistant.components import mqtt
from homeassistant.components.weather import WeatherEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.sun import is_up

from . import parser
from .const import (
    CONF_PREFIX,
    CONF_STATION_ID,
    CONF_TEMPERATURE_UNIT,
    DOMAIN,
    EXPIRE_AFTER,
)
from .entity import device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the weather entity once a temperature has been seen."""
    prefix = entry.data[CONF_PREFIX]
    weather = WeatherDisplayWeather(entry)
    added = False

    @callback
    def add() -> None:
        nonlocal added
        if not added:
            added = True
            async_add_entities([weather])

    if er.async_get(hass).async_get_entity_id(
        "weather", DOMAIN, f"{entry.entry_id}_weather"
    ):
        add()

    @callback
    def received(msg: mqtt.ReceiveMessage) -> None:
        topic = msg.topic[len(prefix) + 1 :]
        text = parser.unwrap(msg.payload)
        if text is None or not weather.handle(topic, text):
            return
        if topic == "temp":
            add()
        if weather.hass is not None:
            weather.async_write_ha_state()

    @callback
    def expire(_now) -> None:
        weather.expire()

    entry.async_on_unload(
        async_track_time_interval(hass, expire, timedelta(seconds=30))
    )
    entry.async_on_unload(
        await mqtt.async_subscribe(hass, f"{prefix}/#", received)
    )


class WeatherDisplayWeather(WeatherEntity):
    """Current conditions. Weather Display sends no forecast over MQTT."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry) -> None:
        self._attr_unique_id = f"{entry.entry_id}_weather"
        self._attr_device_info = device_info(entry)
        self._attr_available = False
        self._heard = 0.0
        self._symbol: str | None = None
        self._unit = entry.data[CONF_TEMPERATURE_UNIT]
        self._attr_native_temperature_unit = self._unit
        self._attr_native_wind_speed_unit = "km/h"
        self._attr_native_pressure_unit = "hPa"
        if station := entry.data.get(CONF_STATION_ID):
            self.entity_id = f"weather.{station.lower()}"

    @property
    def condition(self) -> str | None:
        """Worked out on read, so day and night stay right."""
        if self._symbol is None:
            return None
        return parser.condition(self._symbol, is_up(self.hass))

    @callback
    def handle(self, topic: str, text: str) -> bool:
        """Store a value, returning False for topics not shown here."""
        value = parser.number(text)
        if topic == "symbol":
            self._symbol = text
        elif topic == "temp":
            self._attr_native_temperature = value
            if unit := parser.unit(text, "temperature"):
                self._attr_native_temperature_unit = self._unit = unit
        elif topic == "dewpoint":
            self._attr_native_dew_point = value
        elif topic == "apparent":
            # Always sent in Celsius.
            if value is not None and self._unit == "°F":
                value = value * 9 / 5 + 32
            self._attr_native_apparent_temperature = value
        elif topic == "humidity":
            self._attr_humidity = value
        elif topic == "baro":
            self._attr_native_pressure = value
            if unit := parser.unit(text, "pressure"):
                self._attr_native_pressure_unit = unit
        elif topic == "wind_speed":
            self._attr_native_wind_speed = value
            if unit := parser.unit(text, "wind"):
                self._attr_native_wind_speed_unit = unit
        elif topic == "wind_dir_deg":
            self._attr_wind_bearing = value
        elif topic == "uv":
            self._attr_uv_index = value
        else:
            return False
        self._attr_available = True
        self._heard = time.monotonic()
        return True

    @callback
    def expire(self) -> None:
        """Go unavailable when Weather Display has stopped sending."""
        if not self._attr_available or time.monotonic() - self._heard < EXPIRE_AFTER:
            return
        self._attr_available = False
        if self.hass is not None:
            self.async_write_ha_state()
