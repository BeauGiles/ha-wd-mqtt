# Weather Display MQTT: documentation

## Make your MQTTin.txt

Use the [generator](https://beaugiles.github.io/ha-wd-mqtt/docs/) to choose values and a topic prefix, or copy [the full file](weather-display/MQTTin.txt).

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
| Symbol and Forecast | `wd/symbol` | `%iconnumber%` |
| Wind Chill | `wd/windchill` | `%windch%` |
| Minimum Wind Chill | `wd/min_windchill` | `%minwindch%` |
| Minimum Wind Chill Time | `wd/min_windchill_time` | `%minwindcht%` |
| Maximum Wind Chill | `wd/max_windchill` | `%maxwindchill%` |
| Maximum Wind Chill Time | `wd/max_windchill_time` | `%maxwindchillt%` |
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
