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
assert p.forecast(p.unwrap("wd{ 5 }")) == "dry"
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
assert topics == set(re.findall(r"^wd/(\w+):", template, re.M))
print("ok", len(topics), "topics")

# DOCS.md and the generator are up to date.
import subprocess
import sys

docs = [root / "DOCS.md", root / "docs/index.html"]
before = [f.read_text() for f in docs]
subprocess.run([sys.executable, root / "scripts/build_docs.py"], check=True)
assert before == [f.read_text() for f in docs], "run scripts/build_docs.py"
print("docs ok")
