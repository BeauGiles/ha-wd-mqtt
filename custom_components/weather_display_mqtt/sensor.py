"""Sensors created as Weather Display topics arrive."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components import mqtt
from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import parser
from .const import CONF_PREFIX, CONF_TEMPERATURE_UNIT, DOMAIN


@dataclass(frozen=True, kw_only=True)
class WDSensor(SensorEntityDescription):
    """One sensor. kind "text" and "forecast" are not numbers."""

    topic: str
    kind: str = "number"


def _s(key, topic, name, icon, kind="number", unit=None):
    return WDSensor(
        key=key,
        topic=topic,
        name=name,
        icon=f"mdi:{icon}",
        kind=kind,
        native_unit_of_measurement=unit,
        state_class=(
            None if kind in ("text", "forecast", "symbol")
            else SensorStateClass.MEASUREMENT
        ),
    )


SENSORS = (
    _s("temperature", "temp", "Temperature", "thermometer", "temperature"),
    # %apparenttempc% and %cloudheightmeters% are always metric.
    _s("apparent_temperature", "apparent", "Apparent Temperature", "thermometer", unit="°C"),
    _s("dewpoint", "dewpoint", "Dew Point", "weather-fog", "temperature"),
    _s("heat_index", "heatindex", "Heat Index", "thermometer", "temperature"),
    _s("humidex", "humidex", "Humidex", "thermometer", "temperature"),
    _s("indoor_temperature", "indoor_temp", "Indoor Temperature", "thermometer", "temperature"),
    _s("today_max_temperature", "max_temp", "Today Max Temperature", "thermometer", "temperature"),
    _s("today_min_temperature", "min_temp", "Today Min Temperature", "thermometer", "temperature"),
    _s("humidity", "humidity", "Humidity", "water-percent", unit="%"),
    _s("indoor_humidity", "indoor_hum", "Indoor Humidity", "water-percent", unit="%"),
    _s("pressure", "baro", "Pressure", "trending-up", "pressure"),
    _s("cloud_height", "cloud_height", "Cloud Height", "cloud-outline", unit="m"),
    _s("uv_index", "uv", "UV Index", "white-balance-sunny", unit="UV index"),
    _s("vp_solar", "solar", "VP Solar", "solar-power", unit="W/m²"),
    _s("wind_speed", "wind_speed", "Wind Speed", "weather-windy-variant", "wind"),
    _s("10_min_avg_wind_speed", "wind_avg10", "10 Min Avg Wind Speed", "weather-windy-variant", "wind"),
    _s("wind_degrees", "wind_dir_deg", "Wind Degrees", "subdirectory-arrow-right", unit="°"),
    _s("wind_direction", "wind_dir_label", "Wind Direction", "subdirectory-arrow-right", "text"),
    _s("wind_gust_last_hour", "gust_hour", "Wind Gust Last Hour", "weather-windy", "wind"),
    _s("wind_gust_last_day", "gust_day", "Wind Gust Last Day", "weather-windy", "wind"),
    _s("daily_rain", "rain_day", "Daily Rain", "weather-rainy", "rain"),
    _s("yesterday_rain", "rain_yesterday", "Yesterday Rain", "weather-rainy", "rain"),
    _s("monthly_rain", "rain_month", "Monthly Rain", "weather-rainy", "rain"),
    _s("yearly_rain", "rain_year", "Yearly Rain", "weather-rainy", "rain"),
    _s("rain_rate", "rain_rate", "Rain Rate", "weather-rainy", "rain_rate"),
    _s("symbol", "symbol", "Symbol", "triangle-outline", "symbol"),
    _s("forecast", "symbol", "Forecast", "card-text-outline", "forecast"),
    _s("conditions", "forecast", "Conditions", "weather-partly-cloudy", "text"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Subscribe to the prefix and add each sensor when its topic first arrives."""
    prefix = entry.data[CONF_PREFIX]
    entities: dict[str, WeatherDisplaySensor] = {}
    # Shared between sensors: rain rate has no unit of its own.
    seen: dict[str, str] = {}

    @callback
    def add(descriptions: list[WDSensor]) -> None:
        new = [WeatherDisplaySensor(entry, d, seen) for d in descriptions]
        entities.update({e.entity_description.key: e for e in new})
        async_add_entities(new)

    # Sensors seen before a restart come back straight away.
    known = {
        item.unique_id
        for item in er.async_entries_for_config_entry(
            er.async_get(hass), entry.entry_id
        )
    }
    add([d for d in SENSORS if f"{entry.entry_id}_{d.key}" in known])

    @callback
    def received(msg: mqtt.ReceiveMessage) -> None:
        topic = msg.topic[len(prefix) + 1 :]
        matching = [d for d in SENSORS if d.topic == topic]
        text = parser.unwrap(msg.payload)
        if not matching or text is None:
            return
        # Only rain topics: pressure in inches also reads "in.".
        is_rain = any(d.kind == "rain" for d in matching)
        if is_rain and (rain := parser.unit(text, "rain")) is not None:
            seen["rain"] = rain
        add([d for d in matching if d.key not in entities])
        for description in matching:
            entities[description.key].handle(text)

    entry.async_on_unload(
        await mqtt.async_subscribe(hass, f"{prefix}/#", received)
    )


class WeatherDisplaySensor(SensorEntity):
    """A value from Weather Display."""

    entity_description: WDSensor
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self, entry: ConfigEntry, description: WDSensor, seen: dict[str, str]
    ) -> None:
        self.entity_description = description
        self._seen = seen
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_available = False
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Weather Display",
            name=entry.data[CONF_NAME],
        )
        kind = description.kind
        default = {
            "temperature": entry.data[CONF_TEMPERATURE_UNIT],
            "wind": "km/h",
            "rain": "mm",
            "rain_rate": "mm",
            "pressure": "hPa",
        }.get(kind)
        if default:
            self._attr_native_unit_of_measurement = default

    @callback
    def handle(self, text: str) -> None:
        """Store a new value."""
        kind = self.entity_description.kind
        if kind == "text":
            value = text
        elif kind == "forecast":
            value = parser.forecast(text)
        else:
            value = parser.number(text)
            if kind == "symbol" and value is not None:
                value = int(value)
            if kind == "rain_rate":
                self._attr_native_unit_of_measurement = self._seen.get("rain", "mm")
            elif (found := parser.unit(text, kind)) is not None:
                self._attr_native_unit_of_measurement = found
        self._attr_native_value = value
        self._attr_available = True
        # Not yet added on the first message; HA writes the state when it is.
        if self.hass is not None:
            self.async_write_ha_state()
