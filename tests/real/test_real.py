"""Load the integration into a real Home Assistant.

tests/test_integration.py stands in for Home Assistant, so it can't notice when
Home Assistant itself changes. This does. See .github/workflows/validate.yml.
"""

import logging
from pathlib import Path

from homeassistant.const import __version__
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_fire_mqtt_message

DOMAIN = "weather_display_mqtt"
MQTTIN = Path(__file__).parents[2] / "weather-display" / "MQTTin.txt"


def samples():
    """A plausible message for every line of the full MQTTin.txt."""
    for line in MQTTIN.read_text(encoding="latin-1").splitlines():
        if ":{" not in line:
            continue
        topic = line.split(":{")[0]
        if topic.endswith("date"):
            value = "27/12/2026"
        elif topic.endswith("time") or "rise" in topic or "set" in topic:
            value = "3:12 PM"
        else:
            value = "21.0"
        yield topic, "wd{ %s }" % value


async def test_station(hass, mqtt_mock, enable_custom_integrations, caplog):
    """Set up a station, send it everything, reconfigure it and remove it."""
    await hass.config.async_set_time_zone("Australia/Sydney")

    async def send(topic, payload):
        async_fire_mqtt_message(hass, topic, payload)
        await hass.async_block_till_done()

    def state(entity_id):
        found = hass.states.get(entity_id)
        assert found, f"{entity_id} is missing"
        return found

    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert flow["type"] == "form", flow
    values = {"prefix": "wd", "name": "WD", "temperature_unit": "°C"}
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], values | {"station_id": "CW1234"}
    )
    assert result["type"] == "create_entry", result
    entry = result["result"]
    await hass.async_block_till_done()

    for topic, payload in samples():
        await send(topic, payload)

    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    missing = [
        e.entity_id
        for e in entities
        if not e.disabled and hass.states.get(e.entity_id) is None
    ]
    assert len(entities) > 45 and not missing, (len(entities), missing)
    assert state("sensor.cw1234_temperature").state.startswith("21")
    assert state("sensor.cw1234_wind_degrees").attributes["state_class"] == (
        "measurement_angle"
    )
    assert state("sensor.cw1234_daily_rain").attributes["state_class"] == (
        "total_increasing"
    )
    assert state("weather.cw1234").attributes["temperature"] == 21
    assert state("binary_sensor.cw1234_receiving_data").state == "on"

    assert state("binary_sensor.cw1234_raining").state == "off"
    await send("wd/rain_day", "wd{ 21.2 }")
    assert state("binary_sensor.cw1234_raining").state == "on"

    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
    )
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], values | {"name": "WD2"}
    )
    assert result["reason"] == "reconfigure_successful", result
    await hass.async_block_till_done()
    # Back after the reload, before any rain message.
    assert state("binary_sensor.cw1234_raining").state == "unavailable"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    ours = [
        r.getMessage()
        for r in caplog.records
        if r.levelno >= logging.WARNING
        and DOMAIN in f"{r.name} {r.getMessage()}"
        and "has not been tested" not in r.getMessage()
    ]
    assert not ours, ours
    print(f"Home Assistant {__version__}: {len(entities)} entities")
