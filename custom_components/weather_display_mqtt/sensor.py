"""Sensors created as Weather Display topics arrive."""

from __future__ import annotations

from dataclasses import dataclass
import time

from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util, slugify

from . import parser
from .const import (
    CONF_STATION_ID,
    CONF_TEMPERATURE_UNIT,
    EXPIRE_AFTER,
)
from .entity import device_info


@dataclass(frozen=True, kw_only=True)
class WDSensor(SensorEntityDescription):
    """One sensor. kind "text" and "timestamp" are not numbers."""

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
    "angle": SensorDeviceClass.WIND_DIRECTION,
    "timestamp": SensorDeviceClass.TIMESTAMP,
}
# A change or a rolling amount is not a reading or a running total.
_NO_DEVICE_CLASS = {"temperature_change_hour", "rain_hour", "evapotranspiration"}
_TOTALS = {"daily_rain", "monthly_rain", "yearly_rain"}
_NO_STATE_CLASS = {
    "today_max_temperature", "today_min_temperature", "max_humidity",
    "min_humidity", "today_min_wind_chill", "today_max_wind_chill",
    "wind_gust_last_hour",
    "wind_gust_last_day", "yesterday_rain",
}


# Decimal places to show. Left to itself, HA shows rain as whole millimetres.
_PRECISION = {"rain": 1, "rain_rate": 1, "pressure": 1, "wind": 1, "height": 0}


# The date and time would fill the activity log. HA has its own sun times.
_OFF_BY_DEFAULT = {
    "date", "last_updated", "sunrise", "sunset", "moonrise", "moonset"
}


def _state_class(key, kind):
    if kind in ("text", "timestamp") or key in _NO_STATE_CLASS:
        return None
    if kind == "angle":
        return SensorStateClass.MEASUREMENT_ANGLE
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
        entity_registry_enabled_default=key not in _OFF_BY_DEFAULT,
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
    _s("wind_degrees", "wind_dir_deg", "Wind Degrees", "subdirectory-arrow-right", "angle", "°"),
    _s("wind_direction", "wind_dir_label", "Wind Direction", "subdirectory-arrow-right", "text"),
    _s("wind_gust_last_hour", "gust_hour", "Wind Gust Last Hour", "weather-windy", "wind"),
    _s("wind_gust_last_day", "gust_day", "Wind Gust Last Day", "weather-windy", "wind"),
    _s("daily_rain", "rain_day", "Daily Rain", "weather-rainy", "rain"),
    _s("yesterday_rain", "rain_yesterday", "Yesterday Rain", "weather-rainy", "rain"),
    _s("monthly_rain", "rain_month", "Monthly Rain", "weather-rainy", "rain"),
    _s("yearly_rain", "rain_year", "Yearly Rain", "weather-rainy", "rain"),
    _s("rain_rate", "rain_rate", "Rain Rate", "weather-rainy", "rain_rate"),
    _s("conditions", "forecast", "Conditions", "weather-partly-cloudy", "text"),
    _s("wind_chill", "windchill", "Wind Chill", "snowflake-thermometer", "temperature"),
    _s("today_min_wind_chill", "min_windchill", "Today Min Wind Chill", "snowflake-thermometer", "temperature"),
    _s("today_max_wind_chill", "max_windchill", "Today Max Wind Chill", "snowflake-thermometer", "temperature"),
    _s("feels_like", "feels_like", "Feels Like", "thermometer", "temperature"),
    _s("wet_bulb", "wet_bulb", "Wet Bulb", "thermometer-water", "temperature"),
    _s("temperature_change_hour", "temperature_change_hour", "Temperature Change Last Hour", "thermometer-lines", "temperature"),
    _s("high_baro", "high_baro", "Today High Pressure", "gauge-full", "pressure"),
    _s("low_baro", "low_baro", "Today Low Pressure", "gauge-low", "pressure"),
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
    _s("last_updated", "time", "Last Updated", "clock-outline", "timestamp"),
)

# Record time topics, shown as the "time" attribute of the sensor named here.
_TIMES = {
    "max_temp_time": "today_max_temperature",
    "min_temp_time": "today_min_temperature",
    "max_windchill_time": "today_max_wind_chill",
    "min_windchill_time": "today_min_wind_chill",
    "max_gust_time": "wind_gust_last_day",
    "high_baro_time": "high_baro",
    "low_baro_time": "low_baro",
}

# These topics have no sensor of their own, but are not unknown.
_TOPICS = frozenset(d.topic for d in SENSORS) | {"symbol", *_TIMES}

# Sensors an earlier version had. Symbol is now an attribute of Conditions, and
# Forecast repeated it in words. Wind chill took Clientraw's names.
# The record time sensors had their topic as their key.
_RETIRED = {
    "symbol", "forecast", "windchill", "min_windchill", "max_windchill", *_TIMES
}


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
    station = entry.runtime_data
    entities: dict[str, WeatherDisplaySensor] = {}
    # Shared between sensors: rain rate has no unit of its own.
    seen: dict[str, str] = {}

    @callback
    def add(descriptions: list[WDSensor]) -> None:
        new = [WeatherDisplaySensor(entry, d, seen) for d in descriptions]
        entities.update({e.entity_description.key: e for e in new})
        async_add_entities(new)

    # Sensors seen before a restart come back straight away.
    registry = er.async_get(hass)
    start = f"{entry.entry_id}_custom_"
    known = set()
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if item.domain != "sensor":
            continue
        # A retired sensor, or a plain text one whose topic is now supported.
        replaced = item.unique_id.startswith(start) and (
            item.unique_id[len(start) :] in _TOPICS
        )
        if replaced or item.unique_id.removeprefix(f"{entry.entry_id}_") in _RETIRED:
            registry.async_remove(item.entity_id)
        else:
            known.add(item.unique_id)
    restored = [d for d in SENSORS if f"{entry.entry_id}_{d.key}" in known]
    restored += [_custom(u[len(start) :]) for u in known if u.startswith(start)]
    add(restored)

    @callback
    def received(topic: str, text: str) -> None:
        if topic in _TOPICS:
            matching = [d for d in SENSORS if d.topic == topic]
        else:
            matching = [_custom(topic)]
        # Only rain topics: pressure in inches also reads "in.".
        is_rain = any(d.kind == "rain" for d in matching)
        if is_rain and (rain := parser.unit(text, "rain")) is not None:
            seen["rain"] = rain
        # Weather Display sends the date on its own, ahead of the time.
        if topic == "date":
            seen["date"] = text
        if topic == "symbol" and (number := parser.number(text)) is not None:
            seen["symbol"] = int(number)
            if conditions := entities.get("conditions"):
                conditions.refresh()
        if key := _TIMES.get(topic):
            seen[f"time:{key}"] = text
            if value_sensor := entities.get(key):
                value_sensor.refresh()
        add([d for d in matching if d.key not in entities])
        for description in matching:
            entities[description.key].handle(text)

    @callback
    def expire() -> None:
        for entity in entities.values():
            entity.expire()

    @callback
    def remove_unused() -> None:
        """Delete the sensors that have gone unavailable."""
        if not station.steady():
            raise HomeAssistantError(
                "Wait until Weather Display has been sending for 5 minutes"
            )
        for key, entity in list(entities.items()):
            # A disabled sensor is never added, so it has no hass.
            if entity.hass is None or entity.available:
                continue
            registry.async_remove(entity.entity_id)
            del entities[key]

    station.listeners.append(received)
    station.tickers.append(expire)
    station.remove_unused = remove_unused


class WeatherDisplaySensor(RestoreSensor):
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
        self._heard = 0.0
        station = entry.data.get(CONF_STATION_ID)
        self._attr_device_info = device_info(entry)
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

    async def async_added_to_hass(self) -> None:
        """Show the value from before a restart until a new one arrives."""
        await super().async_added_to_hass()
        if self._heard:
            return
        state = await self.async_get_last_state()
        data = await self.async_get_last_sensor_data()
        # Not if it had already gone stale, and not over a message just received.
        if self._heard or data is None or state is None:
            return
        if state.state in ("unavailable", "unknown"):
            return
        if self.entity_description.key == "conditions" and "symbol" in state.attributes:
            self._seen.setdefault("symbol", state.attributes["symbol"])
        if "time" in state.attributes:
            key = f"time:{self.entity_description.key}"
            self._seen.setdefault(key, state.attributes["time"])
        self._attr_native_value = data.native_value
        if data.native_unit_of_measurement:
            self._attr_native_unit_of_measurement = data.native_unit_of_measurement
        self._attr_available = True
        self._heard = time.monotonic()

    @property
    def suggested_display_precision(self) -> int | None:
        """One more decimal place for inches and inHg."""
        places = _PRECISION.get(self.entity_description.kind)
        unit = str(getattr(self, "_attr_native_unit_of_measurement", None) or "")
        return 2 if places and unit.startswith("in") else places

    @property
    def extra_state_attributes(self) -> dict[str, int | str] | None:
        """The icon number on Conditions, or when a record was set."""
        key = self.entity_description.key
        if key == "conditions" and "symbol" in self._seen:
            return {"symbol": self._seen["symbol"]}
        if when := self._seen.get(f"time:{key}"):
            return {"time": when}
        return None

    @callback
    def refresh(self) -> None:
        """Write the state again after an attribute changed."""
        if self.hass is not None and self._attr_available:
            self.async_write_ha_state()

    @callback
    def expire(self) -> None:
        """Go unavailable when Weather Display has stopped sending this value."""
        if not self._attr_available or time.monotonic() - self._heard < EXPIRE_AFTER:
            return
        self._attr_available = False
        if self.hass is not None:
            self.async_write_ha_state()

    @callback
    def handle(self, text: str) -> None:
        """Store a new value."""
        kind = self.entity_description.kind
        if kind == "text":
            value = text[:255]
        elif kind == "timestamp":
            value = parser.timestamp(self._seen.get("date"), text, dt_util.now())
        else:
            value = parser.number(text)
            if kind == "rain_rate":
                self._attr_native_unit_of_measurement = f"{self._seen.get('rain', 'mm')}/h"
            elif (found := parser.unit(text, kind)) is not None:
                self._attr_native_unit_of_measurement = found
        self._attr_native_value = value
        self._attr_available = True
        self._heard = time.monotonic()
        # Not yet added on the first message; HA writes the state when it is.
        if self.hass is not None:
            self.async_write_ha_state()
