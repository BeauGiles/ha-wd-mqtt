"""Parse Weather Display MQTT payloads. No Home Assistant imports."""

from __future__ import annotations

from datetime import datetime
import re

FORECASTS = (
    "sunny", "clear night", "cloudy", "cloudy2", "night cloudy", "dry", "fog",
    "haze", "heavyrain", "mainly fine", "mist", "night fog", "night heavy rain",
    "night overcast", "night rain", "night showers", "night snow",
    "night thunder", "overcast", "partly cloudy", "rain", "rain2", "showers",
    "sleet", "sleet showers", "snow", "snow melt", "snow showers2", "sunny",
    "thunder showers", "thunder showers2", "thunder storms", "tornado", "windy",
    "stopped raining", "windy rain", "sunrise", "sunset",
)

# Weather Display unit text (lower case) to Home Assistant unit, per kind.
UNITS = {
    "temperature": {"°c": "°C", "°f": "°F"},
    "wind": {"km/h": "km/h", "kmh": "km/h", "mph": "mph", "m/s": "m/s",
             "kts": "kn", "knots": "kn", "kn": "kn"},
    "rain": {"mm": "mm", "in": "in", "in.": "in"},
    "pressure": {"hpa": "hPa", "mb": "mbar", "kpa": "kPa", "mmhg": "mmHg",
                 "in": "inHg", "in.": "inHg", "inhg": "inHg"},
}

_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def unwrap(payload: str) -> str | None:
    """Return the text inside the braces, or None if there is no value."""
    start = payload.find("{")
    end = payload.find("}", start + 1)
    if start < 0 or end < 0:
        return None
    text = payload[start + 1 : end].strip()
    # An unreplaced %variable% means Weather Display did not know it.
    if not text or (text.startswith("%") and text.endswith("%")):
        return None
    return text


def number(text: str) -> float | None:
    """Return the first number in the text."""
    match = _NUMBER.search(text.replace(",", ""))
    return float(match.group()) if match else None


def unit(text: str, kind: str) -> str | None:
    """Return the unit Weather Display sent after the number, if recognised."""
    for word in text.lower().split():
        word = _NUMBER.sub("", word, count=1) or word
        if word in UNITS.get(kind, {}):
            return UNITS[kind][word]
    return None


def forecast(text: str) -> str | None:
    """Turn a Weather Display icon number into words."""
    value = number(text)
    if value is None:
        return None
    index = int(value)
    return FORECASTS[index] if 0 <= index < len(FORECASTS) else "unknown"


# Home Assistant weather condition for each icon number, in FORECASTS order.
CONDITIONS = (
    "sunny", "clear-night", "cloudy", "cloudy", "cloudy", "sunny", "fog",
    "fog", "pouring", "sunny", "fog", "fog", "pouring", "cloudy", "rainy",
    "rainy", "snowy", "lightning", "cloudy", "partlycloudy", "rainy", "rainy",
    "rainy", "snowy-rainy", "snowy-rainy", "snowy", "snowy-rainy", "snowy",
    "sunny", "lightning-rainy", "lightning-rainy", "lightning-rainy",
    "exceptional", "windy", "cloudy", "rainy", "sunny", "sunny",
)


def condition(text: str, daytime: bool) -> str | None:
    """Turn a Weather Display icon number into a weather condition."""
    value = number(text)
    if value is None or not 0 <= int(value) < len(CONDITIONS):
        return None
    result = CONDITIONS[int(value)]
    return "clear-night" if result == "sunny" and not daytime else result


_TIME = re.compile(r"(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([ap])?", re.IGNORECASE)


def timestamp(date: str | None, time: str, now: datetime) -> datetime | None:
    """Combine Weather Display's date and time, in the time zone of now.

    The date order follows the Windows settings of the weather PC, so of the
    day-first and month-first readings, take the one nearest to now.
    """
    clock = _TIME.search(time)
    parts = re.findall(r"\d+", date or "")
    if not clock or len(parts) != 3:
        return None
    hour, minute, second = (int(clock[i] or 0) for i in (1, 2, 3))
    if half := (clock[4] or "").lower():
        hour = hour % 12 + (12 if half == "p" else 0)
    a, b, c = (int(p) for p in parts)
    if len(parts[0]) == 4:
        readings = [(a, b, c)]
    else:
        year = c + 2000 if c < 100 else c
        readings = [(year, b, a), (year, a, b)]
    found = []
    for year, month, day in readings:
        try:
            found.append(
                datetime(year, month, day, hour, minute, second, tzinfo=now.tzinfo)
            )
        except ValueError:
            pass
    return min(found, key=lambda t: abs(t - now), default=None)


_WRAPPED = re.compile(r'^\s*[^{}\s"]+\{[^{}]*\}\s*$')


def looks_like_weather_display(payload: str) -> bool:
    """True for a payload such as wd{ 32.3 }."""
    return bool(_WRAPPED.match(payload))
