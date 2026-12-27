<p align="center">
  <img src="custom_components/weather_display_mqtt/brand/icon.png" alt="" width="120">
</p>

<h1 align="center">WD MQTT</h1>

<p align="center">Your Weather Display station in Home Assistant, live over MQTT. No YAML.</p>

<p align="center">
  <a href="https://github.com/BeauGiles/ha-wd-mqtt/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/BeauGiles/ha-wd-mqtt/validate.yml?branch=main&label=checks" alt="Checks"></a>
  <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS custom repository"></a>
  <a href="#requirements"><img src="https://img.shields.io/badge/Home%20Assistant-2025.4%2B-41BDF5.svg" alt="Home Assistant 2025.4 or newer"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-lightgrey.svg" alt="MIT license"></a>
</p>

## Quick install

**1. Add the repository and install it**

[![Open your Home Assistant instance and open this repository in the Marketplace (HACS on 2026.10 or older).](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=BeauGiles&repository=ha-wd-mqtt&category=integration)

**2. Set up Weather Display**

[Make your `MQTTin.txt`](https://beaugiles.github.io/ha-wd-mqtt/) and [point Weather Display at your broker](#2-set-up-weather-display).

**3. Add your station**

[![Open your Home Assistant instance and start setting up this integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=weather_display_mqtt)

On Home Assistant 2026.10 or older, restart after installing. If a button doesn't work, see [Install step by step](#install-step-by-step).

> [!WARNING]
> **Unofficial.** This is a community project. It is **not made, endorsed or supported by [Weather Display](https://www.weather-display.com/)**.

## What you get

One device per station:

| Entity | What it shows |
| --- | --- |
| **Weather** | Current conditions for the weather card, including gusts. There is no forecast |
| **Temperature and humidity** | Outside and indoor readings, dew point, feels like, apparent temperature, wet bulb, humidex, heat index, wind chill, and today's highs and lows |
| **Wind** | Speed, 10 minute average, direction, and gusts for the last hour and day |
| **Rain** | Rate, hourly, daily, yesterday, monthly, yearly and evapotranspiration |
| **Pressure and sky** | Pressure, trend, today's high and low, cloud height and cover, conditions |
| **UV and solar** | If your station has the sensors |
| **Sun and moon** | Rise and set times (off by default), moon phase and age |
| **Raining** | On while the daily rain total is going up |
| **Receiving Data** | Turns off when Weather Display stops sending |
| **Remove Unused Sensors** | A button that clears out sensors you no longer send |

Sensors appear as their values arrive, so you only get what you send. Any other `wd/...` line you add to `MQTTin.txt` becomes a plain text sensor. Every value is listed in [DOCS.md](DOCS.md#values).

## Install step by step

### Requirements

- Home Assistant 2025.4 or newer (the integration's icon needs 2026.3)
- The [MQTT integration](https://www.home-assistant.io/integrations/mqtt/) and a broker, such as the Mosquitto app
- Weather Display, able to reach that broker

### 1. Install the integration

**Home Assistant 2026.11 or newer (Marketplace)**

1. Go to **Settings → Marketplace**.
2. In the upper-right corner, select **Add from link**.
3. Enter `BeauGiles/ha-wd-mqtt` and select **Add**. If you're asked for a **Type**, choose **Integration**.
4. Open **WD MQTT** and select **Install**, then restart Home Assistant if asked.

**Home Assistant 2026.10 or older (HACS)**

Requires [HACS](https://hacs.xyz/).

1. In HACS, open **⋮ → Custom repositories**.
2. Add `https://github.com/BeauGiles/ha-wd-mqtt` with type **Integration**.
3. Find **WD MQTT** and select **Download**.
4. Restart Home Assistant.

<details>
<summary><b>Manual install</b></summary>

1. Download this repository's source code and unzip it.
2. Copy `custom_components/weather_display_mqtt` into `config/custom_components/`.
3. Restart Home Assistant.

</details>

### 2. Set up Weather Display

1. Make `MQTTin.txt` with the [generator](https://beaugiles.github.io/ha-wd-mqtt/), or use [the full file](weather-display/MQTTin.txt).
2. Save it in the clientraw folder, often `C:\wdisplay\webfiles`.
3. In Weather Display, open **Setup > Advance/Misc Settings > LED Sign/MQTT**.

| Setting | Value |
| --- | --- |
| Send MQTT data | ticked |
| Server | your MQTT broker's IP address |
| Port | `1883` |
| Topic to publish to | your prefix, such as `wd` |
| Client ID | any name unique on the broker |
| Username and password | a login your broker accepts |
| Update rate | in seconds |
| Send From Custom Data MQTTin.txt file | ticked |

> [!TIP]
> Check the station's latitude and longitude in Weather Display, including North or South and East or West. If sunrise and sunset look wrong, look here first.

### 3. Add your station

Go to **Settings → Devices & services → Add integration → WD MQTT**. If Weather Display is already publishing, the topic prefix is filled in for you.

| Field | What to enter |
| --- | --- |
| Topic prefix | The prefix used in `MQTTin.txt`, such as `wd` |
| Device name | What to call the station |
| Citizen Weather station ID | Optional. Used in entity IDs, such as `sensor.cw1234_temperature` |
| Temperature unit | The unit set in Weather Display |

To change these later, choose **Reconfigure** from the integration's menu. Existing entity IDs stay as they are.

## Examples

Replace `cw1234` with your station ID. Entity IDs are listed on the device's page.

<details>
<summary><b>Show the weather card</b></summary>

```yaml
type: weather-forecast
entity: weather.cw1234
show_forecast: false
```

</details>

<details>
<summary><b>Notify me when the weather station stops sending</b></summary>

```yaml
alias: Weather station offline
triggers:
  - trigger: state
    entity_id: binary_sensor.cw1234_receiving_data
    to: "off"
actions:
  - action: notify.notify
    data:
      message: The weather station has stopped sending.
```

</details>

<details>
<summary><b>Warn me about strong gusts</b></summary>

```yaml
alias: Strong wind
triggers:
  - trigger: numeric_state
    entity_id: sensor.cw1234_wind_gust_last_hour
    above: 60
actions:
  - action: notify.notify
    data:
      message: "Gusts of {{ states('sensor.cw1234_wind_gust_last_hour') }} km/h."
```

</details>

## How it behaves

- **Local:** values come from your broker as Weather Display publishes them. The integration sends nothing to a cloud service.
- **Stale data:** a value goes unavailable after 5 minutes without a message.
- **Restarts:** sensors show their previous value until a new one arrives.
- **Units:** wind, rain and pressure follow what Weather Display sends. Otherwise they are km/h, mm and hPa. Rain rate is per hour.

More in [DOCS.md](DOCS.md#how-it-behaves).

## Moving from another setup

You can keep your history when you switch:

- **Your own MQTT sensors**, from discovery or YAML: [Moving from MQTT sensors](DOCS.md#moving-from-mqtt-sensors)
- **[pilotak/homeassistant-clientraw](https://github.com/pilotak/homeassistant-clientraw):** [Moving from the Clientraw integration](DOCS.md#moving-from-the-clientraw-integration)

> [!WARNING]
> WD MQTT records daily, monthly and yearly rain as running totals. If your old sensors didn't, Home Assistant changes their long-term statistics, and graphs of those three sensors stop showing the older values. Take a backup first, and read [Check statistics](DOCS.md#check-statistics).

## Help

See [Troubleshooting](DOCS.md#troubleshooting). Still stuck? [Open an issue](https://github.com/BeauGiles/ha-wd-mqtt/issues) and attach **Download diagnostics** from the integration, which removes your station ID and name.
