"""Rebuild DOCS.md and docs/index.html from MQTTin.txt and sensor.py."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
source = (ROOT / "custom_components/weather_display_mqtt/sensor.py").read_text()
template = (ROOT / "weather-display/MQTTin.txt").read_text()

names: dict[str, list[str]] = {}
for topic, name in re.findall(r'_s\(\s*"\w+", "(\w+)", "([^"]+)"', source):
    names.setdefault(topic, []).append(name)

# Symbol has no sensor of its own: it is an attribute of Conditions.
names["symbol"] = ["Symbol"]
# Record times are attributes, named after the sensor they belong to.
keys = dict(re.findall(r'_s\(\s*"(\w+)", "\w+", "([^"]+)"', source))
for topic, key in re.findall(r'"(\w+_time)": "(\w+)"', source):
    names[topic] = [f"{keys[key]} Time"]

rows = [
    {"topic": topic, "value": value, "name": " and ".join(names[topic])}
    for topic, value in re.findall(r"^wd/(\w+):(.*)$", template, re.M)
]


def replace(path: str, body: str) -> None:
    file = ROOT / path
    text = file.read_text()
    new, count = re.subn(
        r"(BEGIN GENERATED[^\n]*\n).*?(\n[^\n]*END GENERATED)",
        lambda m: m[1] + body + m[2],
        text,
        flags=re.S,
    )
    assert count == 1, path
    file.write_text(new)


table = ["| Sensor | Topic | Weather Display variable |", "|---|---|---|"]
for row in rows:
    variable = row["value"].strip("{} ")
    table.append(f"| {row['name']} | `wd/{row['topic']}` | `{variable}` |")
replace("DOCS.md", "\n".join(table))
replace("docs/index.html", "const ROWS = " + json.dumps(rows, indent=1) + ";")
