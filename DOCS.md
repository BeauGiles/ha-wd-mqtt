# WD MQTT: documentation

## Make your MQTTin.txt

Use the [generator](https://beaugiles.github.io/ha-wd-mqtt/) to choose values and a topic prefix, or copy [the full file](weather-display/MQTTin.txt).

It starts with the common values ticked. **Default** returns to that set and **Select all** adds the less common ones.

The generator can also tick values from your `clientraw.txt`: upload it, or enter its URL if the site allows other pages to read it.

## Weather Display settings

Open **Setup > Advance/Misc Settings > LED Sign/MQTT**.

| Setting | Value |
|---|---|
| Send MQTT data | ticked |
| Server | your MQTT broker's IP address |
| Port | `1883` |
| Topic to publish to | your prefix, such as `wd` |
| Client ID | any name unique on the broker |
| Username and password | a login your broker accepts |
| Update rate | in seconds |
| Send From Custom Data MQTTin.txt file | ticked |
| Send Custom Data | not needed |

Save `MQTTin.txt` in the clientraw folder, often `C:\wdisplay\webfiles`.

## Home Assistant

Add the integration with the same topic prefix. The station ID is optional and is used in the device name and new entity IDs, such as `sensor.cw1234_temperature`. Use **Reconfigure** to change these later.

## Troubleshooting

- **No sensors:** listen to `wd/#` under Settings > Devices & services > MQTT > Configure. Topics are case-sensitive.
- **Nothing arrives:** check the broker's log for the login, and that `MQTTin.txt` is in the clientraw folder and is not named `MQTTin.txt.txt`.
- **Wrong sunrise or sunset:** check the location and time zone set in Weather Display.
- **Sensors unavailable after a restart:** they return with the next update.

## How it behaves

- **Stale data:** a value goes unavailable after 5 minutes without a message, for example when the weather PC is off or its line has been removed from `MQTTin.txt`.
- **Symbol:** the icon number is the `symbol` attribute of Conditions.
- **Record times:** when a high or low was set is the `time` attribute of that sensor.
- **Off by default:** Date and Last Updated change constantly, and Home Assistant has its own sun times. Those two, Sunrise, Sunset, Moonrise and Moonset can be enabled on the device page.
- **Remove Unused Sensors:** a button on the device page that deletes unavailable sensors, such as ones you have taken out of `MQTTin.txt`. It works once data has been arriving for 5 minutes, and a sensor returns if its topic does.
- **Wind direction:** Wind Degrees records long-term statistics as a compass angle.
- **Raining:** turns on when daily rain goes up, and off after 15 minutes without a further rise. Light drizzle shows only once the rain gauge next tips. It needs the `wd/rain_day` line.
- **Receiving Data:** a diagnostic sensor that turns off after 5 minutes without a message, for outage notifications.
- **Diagnostics:** on the integration entry, **Download diagnostics** saves the latest message on each topic, with the station ID and name removed.
- **Restarts:** sensors show their previous value until a new one arrives.
- **Weather entity:** current conditions, including wind gusts from the last hour, for Home Assistant's weather card. There is no forecast.
- **Last Updated:** built from the `date` and `time` values, in Home Assistant's time zone.
- **Units:** rain, wind and pressure follow what Weather Display sends. Change the displayed unit in each sensor's settings.
- **Statistics:** live readings record long-term statistics, as do today's high and low temperature, both gusts and yesterday's rain. Daily, monthly and yearly rain are running totals.

## Moving from MQTT sensors

For sensors you made yourself on the same `wd/...` topics, through MQTT discovery or `mqtt:` in `configuration.yaml`. Take a Home Assistant backup first. The examples use `sensor.cw1234_...`.

Choose whether to keep your old entity IDs or take the new ones.

### Keep your old entity IDs

Nothing else needs editing.

1. Set up WD MQTT alongside your old sensors and check the values.
2. Note your old entity IDs, then [remove the old sensors](#remove-the-old-sensors).
3. Give each new sensor the old entity ID. The log may say it cannot migrate history: the old history carries on under the old ID.

### Take the new entity IDs

Do this before adding your station. A new ID that already has history keeps that history instead of the old one, so if you've already tried WD MQTT, keep your old IDs.

1. Rename each old sensor to the ID WD MQTT will use, such as `sensor.my_temperature` to `sensor.cw1234_temperature`. The end of each new ID is the sensor's name under [Values](#values) in lower case, such as `wind_speed` for Wind Speed. History and statistics move with the rename. A YAML sensor needs a `unique_id` before it can be renamed.
2. [Remove the old sensors](#remove-the-old-sensors).
3. Add your station, and check that no new entity ID ends in `_2`.
4. Change the old IDs in your dashboards, automations and scripts. Home Assistant doesn't update them when you rename.

Then [check statistics](#check-statistics).

### Remove the old sensors

- **YAML sensors:** delete them from `configuration.yaml`, restart, then delete any left over under **Settings > Devices & services > Entities**.
- **Discovery sensors:** each has a retained message on a `homeassistant/sensor/.../config` topic. The **MQTT info** button on the device's page shows the topic. Clear it by publishing an empty retained message, under **Developer tools > Actions**:

```yaml
action: mqtt.publish
data:
  topic: homeassistant/sensor/your_sensor/config
  payload: ""
  retain: true
```

## Moving from the Clientraw integration

Renaming the new sensors to the Clientraw entity IDs keeps your dashboards, automations and history. The examples use `sensor.cw1234_...`; yours depend on the name in your Clientraw setup.

### Before you start

1. Take a Home Assistant backup.
2. Set up WD MQTT alongside Clientraw and check the values. If both use the same names, the new entity IDs end in `_2`.
3. Note any cards or automations that use Clientraw's Forecast or Symbol sensors.

### Remove Clientraw

1. Delete any `platform: clientraw` block from `configuration.yaml`. If you leave it, Clientraw comes back at the next restart.
2. Remove the Clientraw entry under **Settings > Devices & services**, if there is one.
3. Restart Home Assistant.

### Rename the new sensors

1. Give each new sensor the old entity ID, such as `sensor.cw1234_temperature_2` to `sensor.cw1234_temperature`.
2. If anything uses the Forecast sensor, rename `sensor.cw1234_conditions` to `sensor.cw1234_forecast`. The wording can differ from Clientraw's.
3. Clientraw's Symbol sensor is now the `symbol` attribute of Conditions.

The log may say it cannot migrate history because an entity ID is already in use. That is expected: the old history carries on under the old ID, and the short time recorded under the `_2` ID stays there.

### Check statistics

Open **Developer tools > Statistics**. Deleting removes that sensor's long-term statistics for good.

| Issue | What to do |
|---|---|
| Daily, Monthly or Yearly Rain: the mean type has changed | Home Assistant switches these to running totals by itself. Older values stay in the database, but graphs of these sensors no longer show them. Converting them means rewriting the statistics, so keep your backup |
| Wind Degrees: the mean type has changed | It is now a compass angle. Delete the old statistics to start recording again, or ignore the issue to keep them |
| Rain Rate: the unit has changed from `mm` to `mm/h` | Update the unit without converting the values |
| An ID ending in `_2`, or a sensor you no longer have, has no state | Ignore it to keep the data |

UV Index and VP Solar only exist if your station has those sensors. Clientraw's 60 second average wind speed and daily apparent temperature maximum and minimum have no equivalent here.

## Icon numbers

| Number | Description | Weather condition |
|---|---|---|
| 0 | sunny | `sunny` |
| 1 | clear night | `clear-night` |
| 2 | cloudy | `cloudy` |
| 3 | cloudy2 | `cloudy` |
| 4 | night cloudy | `cloudy` |
| 5 | dry | `sunny` |
| 6 | fog | `fog` |
| 7 | haze | `fog` |
| 8 | heavyrain | `pouring` |
| 9 | mainly fine | `sunny` |
| 10 | mist | `fog` |
| 11 | night fog | `fog` |
| 12 | night heavy rain | `pouring` |
| 13 | night overcast | `cloudy` |
| 14 | night rain | `rainy` |
| 15 | night showers | `rainy` |
| 16 | night snow | `snowy` |
| 17 | night thunder | `lightning` |
| 18 | overcast | `cloudy` |
| 19 | partly cloudy | `partlycloudy` |
| 20 | rain | `rainy` |
| 21 | rain2 | `rainy` |
| 22 | showers | `rainy` |
| 23 | sleet | `snowy-rainy` |
| 24 | sleet showers | `snowy-rainy` |
| 25 | snow | `snowy` |
| 26 | snow melt | `snowy-rainy` |
| 27 | snow showers2 | `snowy` |
| 28 | sunny | `sunny` |
| 29 | thunder showers | `lightning-rainy` |
| 30 | thunder showers2 | `lightning-rainy` |
| 31 | thunder storms | `lightning-rainy` |
| 32 | tornado | `exceptional` |
| 33 | windy | `windy` |
| 34 | stopped raining | `cloudy` |
| 35 | windy rain | `rainy` |
| 36 | sunrise | `sunny` |
| 37 | sunset | `sunny` |

At night, `sunny` is shown as `clear-night`.

## Values

Any other `wd/...` line becomes a plain text sensor.

<!-- BEGIN GENERATED -->
| Sensor | Topic | Weather Display variable |
|---|---|---|
| Apparent Temperature | `wd/apparent` | `%apparenttempc%` |
| Temperature | `wd/temp` | `%tempnounits%` |
| Humidity | `wd/humidity` | `%hum%` |
| Pressure | `wd/baro` | `%baro%` |
| Dew Point | `wd/dewpoint` | `%dew%` |
| Heat Index | `wd/heatindex` | `%heati%` |
| Humidex | `wd/humidex` | `%humidexcelsius%` |
| Indoor Temperature | `wd/indoor_temp` | `%indoortemp%` |
| Indoor Humidity | `wd/indoor_hum` | `%indoorhum%` |
| Today Max Temperature | `wd/max_temp` | `%maxtempnodp%` |
| Today Min Temperature | `wd/min_temp` | `%mintempnodp%` |
| Cloud Height | `wd/cloud_height` | `%cloudheightmeters%` |
| UV Index | `wd/uv` | `%VPuv%` |
| VP Solar | `wd/solar` | `%VPsolar%` |
| Wind Speed | `wd/wind_speed` | `%avgspd%` |
| 10 Min Avg Wind Speed | `wd/wind_avg10` | `%avtenminutewind%` |
| Wind Degrees | `wd/wind_dir_deg` | `%dirdeg%` |
| Wind Direction | `wd/wind_dir_label` | `%dirlabel%` |
| Wind Gust Last Day | `wd/gust_day` | `%maxgst%` |
| Wind Gust Last Hour | `wd/gust_hour` | `%maxgsthr%` |
| Daily Rain | `wd/rain_day` | `%dayrn%` |
| Monthly Rain | `wd/rain_month` | `%monthrn%` |
| Yearly Rain | `wd/rain_year` | `%yearrn%` |
| Yesterday Rain | `wd/rain_yesterday` | `%yesterdayrain%` |
| Rain Rate | `wd/rain_rate` | `%currentrainratehr%` |
| Conditions | `wd/forecast` | `%weathercond%` |
| Symbol | `wd/symbol` | `%iconnumber%` |
| Wind Chill | `wd/windchill` | `%windch%` |
| Today Min Wind Chill | `wd/min_windchill` | `%minwindch%` |
| Today Min Wind Chill Time | `wd/min_windchill_time` | `%minwindcht%` |
| Today Max Wind Chill | `wd/max_windchill` | `%maxwindchill%` |
| Today Max Wind Chill Time | `wd/max_windchill_time` | `%maxwindchillt%` |
| Feels Like | `wd/feels_like` | `%feelslikedp%` |
| Wet Bulb | `wd/wet_bulb` | `%wetbulb%` |
| Temperature Change Last Hour | `wd/temperature_change_hour` | `%tempchangehour%` |
| Today Max Temperature Time | `wd/max_temp_time` | `%maxtempt%` |
| Today Min Temperature Time | `wd/min_temp_time` | `%mintempt%` |
| Wind Gust Last Day Time | `wd/max_gust_time` | `%maxgstt%` |
| Today High Pressure | `wd/high_baro` | `%highbaro%` |
| Today High Pressure Time | `wd/high_baro_time` | `%highbarot%` |
| Today Low Pressure | `wd/low_baro` | `%lowbaro%` |
| Today Low Pressure Time | `wd/low_baro_time` | `%lowbarot%` |
| Pressure Change Last Hour | `wd/pressure_change_hour` | `%trend%` |
| Pressure Trend | `wd/pressure_trend` | `%pressuretrendname%` |
| Hourly Rain | `wd/rain_hour` | `%hourrn%` |
| Daily Evapotranspiration | `wd/evapotranspiration` | `%VPet%` |
| Cloud Cover | `wd/cloud_cover` | `%Currentsolardescription%` |
| Sunrise | `wd/sunrise` | `%sunrise%` |
| Sunset | `wd/sunset` | `%sunset%` |
| Moonrise | `wd/moonrise` | `%moonrise%` |
| Moonset | `wd/moonset` | `%moonset%` |
| Moon Phase | `wd/moon_phase` | `%moonphase%` |
| Moon Age | `wd/moon_age` | `%moonage%` |
| Max Humidity | `wd/max_hum` | `%highhum%` |
| Min Humidity | `wd/min_hum` | `%lowhum%` |
| Station | `wd/station` | `%stationname%` |
| Date | `wd/date` | `%date%` |
| Last Updated | `wd/time` | `%time%` |
<!-- END GENERATED -->
