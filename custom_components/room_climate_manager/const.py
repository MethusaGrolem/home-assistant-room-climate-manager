"""Constants for Room Climate Manager."""

DOMAIN = "room_climate_manager"

CONF_ROOM_NAME = "room_name"
CONF_CLIMATE_ENTITY = "climate_entity"
CONF_WINDOW_SENSORS = "window_sensors"
CONF_PRESENCE_ENTITY = "presence_entity"
CONF_APARTMENT_DAY_TEMP = "apartment_day_temp"
CONF_APARTMENT_NIGHT_TEMP = "apartment_night_temp"
CONF_ROOM_DAY_TEMP = "room_day_temp"
CONF_ROOM_NIGHT_TEMP = "room_night_temp"
CONF_AWAY_TEMP = "away_temp"
CONF_WINDOW_OPEN_TEMP = "window_open_temp"
CONF_DAY_START = "day_start"
CONF_NIGHT_START = "night_start"

DEFAULTS = {
    CONF_APARTMENT_DAY_TEMP: 20.0,
    CONF_APARTMENT_NIGHT_TEMP: 17.0,
    CONF_AWAY_TEMP: 16.0,
    CONF_WINDOW_OPEN_TEMP: 5.0,
    CONF_DAY_START: "06:30:00",
    CONF_NIGHT_START: "22:00:00",
}
