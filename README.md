# Weather Display MQTT

Home Assistant integration for [Weather Display](https://www.weather-display.com/) over MQTT. No YAML.

See [DOCS.md](DOCS.md) for settings, troubleshooting and every value. The [generator](https://beaugiles.github.io/ha-wd-mqtt/docs/) makes a custom `MQTTin.txt`.

Sensors go unavailable when data stops, keep their values across restarts, and come with a weather entity for the weather card.

## Setup

1. Copy `weather-display/MQTTin.txt` into the Weather Display folder, and point Weather Display's MQTT settings (Setup > Advance/Misc Settings > LED Sign/MQTT) at your Home Assistant broker.
2. Add `https://github.com/BeauGiles/ha-wd-mqtt` to HACS as a custom integration, install it and restart Home Assistant.
3. Settings > Devices & services > Add integration > **Weather Display MQTT**.

If you enter a Citizen Weather (CWOP) station ID, entity IDs use it, such as `sensor.cw1234_temperature`.

To change the prefix, name, station ID or temperature unit later, open the integration's menu and choose **Reconfigure**. Existing entity IDs stay as they are.

Sensors appear as their topics arrive. Any other `wd/...` line you add to `MQTTin.txt` becomes a plain text sensor. To use a prefix other than `wd`, change it in `MQTTin.txt` too.

Wind, rain and pressure units are read from the payload when Weather Display sends them. Otherwise they are km/h, mm and hPa. Rain rate is per hour (mm/h).

## Moving from MQTT discovery sensors

Both can run side by side. To keep existing entity IDs (and their history):

1. Delete the old retained `homeassistant/sensor/weather_display_*/config` topics.
2. Rename each new entity to the old entity ID.
