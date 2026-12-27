"""Sensors created as Weather Display topics arrive."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components import mqtt
from homeassistant.components.sensor import (
    SensorDeviceClass,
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
from homeassistant.util import slugify

from . import parser
from .const import (
    CONF_PREFIX,
    CONF_STATION_ID,
    CONF_TEMPERATURE_UNIT,
    DOMAIN,
)


@dataclass(frozen=True, kw_only=True)
class WDSensor(SensorEntityDescription):
    """One sensor. kind "text" and "forecast" are not numbers."""

    topic: str
    kind: str = "number"


# Types match the clientraw integration, so history carries over from it.
_DEVICE_CLASSES = {
    "temperature": SensorDeviceClass.TEMPERATURE,
    "humidity": SensorDeviceClass.HUMIDITY,
    "wind": SensorDeviceClass.WIND_SPEED,
    "pressure": SensorDeviceClass.ATMOSPHERIC_PRESSURE,
    "rain": SensorDeviceClass.PRECIPITATION,
    "rain_rate": SensorDeviceClass.PRECIPITATION_INTENSITY,
    "height": SensorDeviceClass.DISTANCE,
    "solar": SensorDeviceClass.IRRADIANCE,
}
# A change or a rolling amount is not a reading or a running total.
_NO_DEVICE_CLASS = {"temperature_change_hour", "rain_hour", "evapotranspiration"}
_TOTALS = {"daily_rain", "monthly_rain", "yearly_rain"}
_NO_STATE_CLASS = {
    "today_max_temperature", "today_min_temperature", "max_humidity",
    "min_humidity", "min_windchill", "max_windchill", "wind_gust_last_hour",
    "wind_gust_last_day", "yesterday_rain", "wind_degrees",
}


def _state_class(key, kind):
    if kind in ("text", "forecast", "symbol") or key in _NO_STATE_CLASS:
        return None
    if key in _TOTALS:
        return SensorStateClass.TOTAL_INCREASING
    return SensorStateClass.MEASUREMENT


def _s(key, topic, name, icon, kind="number", unit=None):
    return WDSensor(
        key=key,
        topic=topic,
        name=name,
        icon=f"mdi:{icon}",
        kind=kind,
        native_unit_of_measurement=unit,
        device_class=(
            None if key in _NO_DEVICE_CLASS else _DEVICE_CLASSES.get(kind)
        ),
        state_class=_state_class(key, kind),
    )


SENSORS = (
    _s("temperature", "temp", "Temperature", "thermometer", "temperature"),
    # %apparenttempc% and %cloudheightmeters% are always metric.
    _s("apparent_temperature", "apparent", "Apparent Temperature", "thermometer", "temperature", "°C"),
    _s("dewpoint", "dewpoint", "Dew Point", "weather-fog", "temperature"),
    _s("heat_index", "heatindex", "Heat Index", "thermometer", "temperature"),
    _s("humidex", "humidex", "Humidex", "thermometer", "temperature"),
    _s("indoor_temperature", "indoor_temp", "Indoor Temperature", "thermometer", "temperature"),
    _s("today_max_temperature", "max_temp", "Today Max Temperature", "thermometer", "temperature"),
    _s("today_min_temperature", "min_temp", "Today Min Temperature", "thermometer", "temperature"),
    _s("humidity", "humidity", "Humidity", "water-percent", "humidity", "%"),
    _s("indoor_humidity", "indoor_hum", "Indoor Humidity", "water-percent", "humidity", "%"),
    _s("pressure", "baro", "Pressure", "trending-up", "pressure"),
    _s("cloud_height", "cloud_height", "Cloud Height", "cloud-outline", "height", "m"),
    _s("uv_index", "uv", "UV Index", "white-balance-sunny", unit="UV index"),
    _s("vp_solar", "solar", "VP Solar", "solar-power", "solar", "W/m²"),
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
    _s("windchill", "windchill", "Wind Chill", "snowflake-thermometer", "temperature"),
    _s("min_windchill", "min_windchill", "Minimum Wind Chill", "snowflake-thermometer", "temperature"),
    _s("min_windchill_time", "min_windchill_time", "Minimum Wind Chill Time", "clock-outline", "text"),
    _s("max_windchill", "max_windchill", "Maximum Wind Chill", "snowflake-thermometer", "temperature"),
    _s("max_windchill_time", "max_windchill_time", "Maximum Wind Chill Time", "clock-outline", "text"),
    _s("feels_like", "feels_like", "Feels Like", "thermometer", "temperature"),
    _s("wet_bulb", "wet_bulb", "Wet Bulb", "thermometer-water", "temperature"),
    _s("temperature_change_hour", "temperature_change_hour", "Temperature Change Last Hour", "thermometer-lines", "temperature"),
    _s("max_temp_time", "max_temp_time", "Today Max Temperature Time", "clock-outline", "text"),
    _s("min_temp_time", "min_temp_time", "Today Min Temperature Time", "clock-outline", "text"),
    _s("max_gust_time", "max_gust_time", "Wind Gust Last Day Time", "clock-outline", "text"),
    _s("high_baro", "high_baro", "Today High Pressure", "gauge-full", "pressure"),
    _s("high_baro_time", "high_baro_time", "Today High Pressure Time", "clock-outline", "text"),
    _s("low_baro", "low_baro", "Today Low Pressure", "gauge-low", "pressure"),
    _s("low_baro_time", "low_baro_time", "Today Low Pressure Time", "clock-outline", "text"),
    _s("pressure_change_hour", "pressure_change_hour", "Pressure Change Last Hour", "trending-up", "pressure"),
    _s("pressure_trend", "pressure_trend", "Pressure Trend", "trending-up", "text"),
    _s("rain_hour", "rain_hour", "Hourly Rain", "weather-rainy", "rain"),
    _s("evapotranspiration", "evapotranspiration", "Daily Evapotranspiration", "water-thermometer", "rain"),
    _s("cloud_cover", "cloud_cover", "Cloud Cover", "weather-cloudy", "text"),
    _s("sunrise", "sunrise", "Sunrise", "weather-sunset-up", "text"),
    _s("sunset", "sunset", "Sunset", "weather-sunset-down", "text"),
    _s("moonrise", "moonrise", "Moonrise", "moon-waxing-crescent", "text"),
    _s("moonset", "moonset", "Moonset", "moon-waning-crescent", "text"),
    _s("moon_phase", "moon_phase", "Moon Phase", "moon-full", "number", unit="%"),
    _s("moon_age", "moon_age", "Moon Age", "moon-new", "number", unit="d"),
    _s("max_humidity", "max_hum", "Max Humidity", "water-percent", "humidity", "%"),
    _s("min_humidity", "min_hum", "Min Humidity", "water-percent", "humidity", "%"),
    _s("station", "station", "Station", "home-thermometer-outline", "text"),
    _s("date", "date", "Date", "calendar", "text"),
    _s("last_updated", "time", "Last Updated", "clock-outline", "text"),
)

_TOPICS = frozenset(d.topic for d in SENSORS)


def _custom(topic: str) -> WDSensor:
    """A plain text sensor for a topic this integration does not know."""
    return _s(
        f"custom_{topic}",
        topic,
        topic.replace("_", " ").replace("/", " ").title(),
        "weather-cloudy-arrow-right",
        "text",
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
    restored = [d for d in SENSORS if f"{entry.entry_id}_{d.key}" in known]
    start = f"{entry.entry_id}_custom_"
    restored += [_custom(u[len(start) :]) for u in known if u.startswith(start)]
    add(restored)

    @callback
    def received(msg: mqtt.ReceiveMessage) -> None:
        topic = msg.topic[len(prefix) + 1 :]
        text = parser.unwrap(msg.payload)
        if not topic or text is None:
            return
        if topic in _TOPICS:
            matching = [d for d in SENSORS if d.topic == topic]
        else:
            matching = [_custom(topic)]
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
        station = entry.data.get(CONF_STATION_ID)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Weather Display",
            name=" ".join(filter(None, (entry.data[CONF_NAME], station))),
            serial_number=station or None,
        )
        if station:
            name_key = description.key.removeprefix("custom_")
            # Only a suggestion: HA keeps an existing ID and avoids clashes.
            self.entity_id = f"sensor.{station.lower()}_{slugify(name_key)}"
        kind = description.kind
        default = {
            "temperature": entry.data[CONF_TEMPERATURE_UNIT],
            "wind": "km/h",
            "rain": "mm",
            "rain_rate": "mm/h",
            "pressure": "hPa",
        }.get(kind)
        if default and not description.native_unit_of_measurement:
            self._attr_native_unit_of_measurement = default

    @callback
    def handle(self, text: str) -> None:
        """Store a new value."""
        kind = self.entity_description.kind
        if kind == "text":
            value = text[:255]
        elif kind == "forecast":
            value = parser.forecast(text)
        else:
            value = parser.number(text)
            if kind == "symbol" and value is not None:
                value = int(value)
            if kind == "rain_rate":
                self._attr_native_unit_of_measurement = f"{self._seen.get('rain', 'mm')}/h"
            elif (found := parser.unit(text, kind)) is not None:
                self._attr_native_unit_of_measurement = found
        self._attr_native_value = value
        self._attr_available = True
        # Not yet added on the first message; HA writes the state when it is.
        if self.hass is not None:
            self.async_write_ha_state()
