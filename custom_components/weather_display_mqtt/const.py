"""Constants for Weather Display MQTT."""

DOMAIN = "weather_display_mqtt"
CONF_PREFIX = "prefix"
CONF_STATION_ID = "station_id"
CONF_TEMPERATURE_UNIT = "temperature_unit"
DEFAULT_PREFIX = "wd"
DEFAULT_NAME = "Weather Display"

# Seconds without a message before values are treated as stale.
EXPIRE_AFTER = 300

# Seconds "Raining" stays on after daily rain last went up.
RAIN_HOLD = 900
