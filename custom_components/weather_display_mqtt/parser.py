"""Parse Weather Display MQTT payloads. No Home Assistant imports."""

from __future__ import annotations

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
