from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN
from .forecast import async_forecast_entities
import logging

_LOGGER = logging.getLogger(__name__)

# 定義不同的感測器類型
SENSOR_TYPES = {
    "aqi": "AQI",
    "pm2.5": "PM2.5",
    "pm10": "PM10",
    "o3": "O3",
    "no2": "NO2",
    "so2": "SO2",
    "co": "CO"
}

DEVICE_CLASSES = {
    "aqi": "aqi",  # 如果存在 device_class for AQI，否則可以不設置
    "pm2.5": "pm25",  # PM2.5 濃度
    "pm10": "pm10",  # PM10 濃度
    "o3": "ozone",  # 臭氧濃度
    "no2": "nitrogen_dioxide",  # 二氧化氮濃度
    "so2": "sulphur_dioxide",  # 二氧化硫濃度
    "co": "carbon_monoxide"  # 一氧化碳濃度
}

async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up Taiwan AQI sensors from a config entry."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]
    # 為每個定義的感測器類型建立對應的感測器
    entities = [AQISensor(coordinator, sensor_type) for sensor_type in SENSOR_TYPES]
    async_add_entities(entities)
    async_add_entities(await async_forecast_entities(hass, config_entry))

UNITS = {
    "pm2.5": "μg/m³",
    "pm10": "μg/m³",
    "o3": "ppb",
    "no2": "ppb",
    "so2": "ppb",
    "co": "ppm",
}


class AQISensor(CoordinatorEntity, SensorEntity):
    """Representation of a Taiwan AQI sensor."""

    def __init__(self, coordinator, sensor_type):
        """Initialize the AQI sensor."""
        super().__init__(coordinator)
        self.sensor_type = sensor_type
        self._attr_name = f"{SENSOR_TYPES[sensor_type]} Sensor ({coordinator.config_entry.data['station']})"
        self._attr_unique_id = f"taiwan_aqi_{sensor_type}_{coordinator.config_entry.data['station']}"
        self._attr_device_class = DEVICE_CLASSES.get(sensor_type)  # 設定 device_class
        self._attr_native_unit_of_measurement = UNITS.get(sensor_type)
        self._attr_state_class = "measurement"  # 設定 state_class 為 measurement 以支持統計

    @property
    def native_value(self):
        """Return the state of the sensor."""
        if self.coordinator.data:
            return self.coordinator.data.get(self.sensor_type)
        return None

    @property
    def extra_state_attributes(self):
        """Return extra state attributes."""
        if not self.coordinator.data:
            return {}
        return {
            "station": self.coordinator.config_entry.data["station"],
            "last_update": self.coordinator.data.get("publishtime"),
            "status": self.coordinator.data.get("status"),
            "pollutant": self.coordinator.data.get("pollutant"),
        }
