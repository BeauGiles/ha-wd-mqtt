"""Run with: python3 tests/test_parser.py"""

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "parser",
    Path(__file__).parents[1] / "custom_components/weather_display_mqtt/parser.py",
)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def num(payload, kind="number"):
    text = p.unwrap(payload)
    return p.number(text), p.unit(text, kind)


# Payloads seen on the live broker.
assert num("wd{32.7 }") == (32.7, None)
assert num("wd{ 17.8°C }", "temperature") == (17.8, "°C")
assert num("wd{ 325 ° }") == (325, None)
assert num("wd{ 22.5 kmh NNW }", "wind") == (22.5, "km/h")
assert num("wd{ 12.6 km/h }", "wind") == (12.6, "km/h")
assert num("wd{   0.0 mm }", "rain") == (0, "mm")
assert num("wd{ 1013.5 hPa }", "pressure") == (1013.5, "hPa")
assert p.unwrap("wd{ NW }") == "NW"
# Imperial forms from the community forum.
assert num("baro{ 29.849 in. }", "pressure") == (29.849, "inHg")
assert num("wind:{ 1.0 mph }", "wind") == (1.0, "mph")
assert num("wd{ 41.1°F }", "temperature") == (41.1, "°F")
# No value.
assert p.unwrap("wd{ }") is None
assert p.unwrap("wd{ %unknown% }") is None
assert p.unwrap("12") is None
# Every line in MQTTin.txt has a named sensor, and the reverse.
import re

root = Path(__file__).parents[1]
source = (root / "custom_components/weather_display_mqtt/sensor.py").read_text()
template = (root / "weather-display/MQTTin.txt").read_text()
topics = set(re.findall(r'_s\(\s*"\w+", "(\w+)"', source))
# The icon number is an attribute, not a sensor.
topics.add("symbol")
topics.update(re.findall(r'"(\w+_time)": "\w+"', source))
assert topics == set(re.findall(r"^wd/(\w+):", template, re.M))
print("ok", len(topics), "topics")

import sys

# Timestamps, conditions and prefix detection.
sys.path.insert(0, str(root / "custom_components/weather_display_mqtt"))
import parser as p
from datetime import datetime, timezone

now = datetime(2026, 4, 5, 15, 30, tzinfo=timezone.utc)
want = datetime(2026, 4, 5, 15, 12, tzinfo=timezone.utc)
for date, clock in (("05/04/2026", "15:12"), ("4/5/2026", "3:12 PM"),
                    ("2026-04-05", "15:12:00"), ("5/04/26", "3:12 p.m.")):
    assert p.timestamp(date, clock, now) == want, (date, clock)
assert p.timestamp(None, "15:12", now) is None
assert p.timestamp("5 April", "15:12", now) is None
assert p.condition("0", False) == "clear-night" and p.condition("34", True) == "cloudy"
assert len(p.CONDITIONS) == len(p.FORECASTS) and p.condition("99", True) is None
assert p.looks_like_weather_display("wd{ 32.3 }")
assert not p.looks_like_weather_display('{"temperature": 3}')
assert not p.looks_like_weather_display("32.3")
print("helpers ok")

# DOCS.md and the generator are up to date.
import subprocess
import sys

docs = [root / "DOCS.md", root / "docs/index.html"]
before = [f.read_text() for f in docs]
subprocess.run([sys.executable, root / "scripts/build_docs.py"], check=True)
assert before == [f.read_text() for f in docs], "run scripts/build_docs.py"
print("docs ok")
