# Weather Display MQTT

Home Assistant integration for [Weather Display](https://www.weather-display.com/) over MQTT. No YAML.

## Setup

1. Copy `weather-display/MQTTin.txt` into the Weather Display folder, and point Weather Display's MQTT settings at your Home Assistant broker.
2. Add `https://github.com/BeauGiles/ha-wd-mqtt` to HACS as a custom integration, install it and restart Home Assistant.
3. Settings > Devices & services > Add integration > **Weather Display MQTT**.

Sensors appear as their topics arrive. To use a prefix other than `wd`, change it in `MQTTin.txt` too.

Wind, rain and pressure units are read from the payload when Weather Display sends them. Otherwise they are km/h, mm and hPa.

## Moving from MQTT discovery sensors

Both can run side by side. To keep existing entity IDs (and their history):

1. Delete the old retained `homeassistant/sensor/weather_display_*/config` topics.
2. Rename each new entity to the old entity ID.
