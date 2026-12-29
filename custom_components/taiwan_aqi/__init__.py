import logging
import requests
from datetime import timedelta
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from .const import DOMAIN, API_URL, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


def _number(value):
    """Return a number, or None when the station reports no reading."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return int(number) if number.is_integer() else number


def _records(data):
    """The API returns either a plain list or {"records": [...]}."""
    records = data.get("records") if isinstance(data, dict) else data
    if not isinstance(records, list):
        raise ValueError("unexpected response format")
    return records


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Set up Taiwan AQI from a config entry."""
    _remove_old_station_entities(hass, config_entry)
    coordinator = AQICoordinator(hass, config_entry)
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][config_entry.entry_id] = coordinator

    # 初始化感測器平台
    await hass.config_entries.async_forward_entry_setups(config_entry, ["sensor"])

    # 立即取得最新資料
    await coordinator.async_refresh()

    return True


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Unload a config entry, so it can be reloaded without a restart."""
    unloaded = await hass.config_entries.async_unload_platforms(config_entry, ["sensor"])
    if unloaded:
        hass.data[DOMAIN].pop(config_entry.entry_id, None)
    return unloaded


def _remove_old_station_entities(hass, config_entry):
    """Remove entities left behind after the station was changed."""
    registry = er.async_get(hass)
    suffix = f"_{config_entry.data['station']}"
    for entity in er.async_entries_for_config_entry(registry, config_entry.entry_id):
        if not entity.unique_id.endswith(suffix):
            registry.async_remove(entity.entity_id)


class AQICoordinator(DataUpdateCoordinator):
    """Class to manage fetching AQI data from the API."""

    def __init__(self, hass, config_entry):
        """Initialize the AQI coordinator."""
        self.hass = hass
        self.config_entry = config_entry
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=UPDATE_INTERVAL),
        )

    async def _async_update_data(self):
        """Fetch data from API."""
        try:
            station = self.config_entry.data["station"]
            api_key = self.config_entry.data["api_key"]  # 使用 config_entry 中的 API Key
            response = await self.hass.async_add_executor_job(self._fetch_data, station, api_key)
            return response
        except Exception as err:
            raise UpdateFailed(f"Failed to fetch data: {err}")

    def _fetch_data(self, station, api_key):
        """Fetch the AQI data from the API."""
        try:
            params = {
                "language": "zh",
                "api_key": api_key
            }
            response = requests.get(API_URL, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            # 過濾出選定的測站資料
            for record in _records(data):
                if record.get("sitename") == station:
                    # 確保數值是以數字形式處理，如果是文字，將其轉換為浮點數或整數
                    return {
                        "aqi": _number(record.get("aqi")),  # 將 AQI 轉換為整數
                        "pm2.5": _number(record.get("pm2.5")),  # 將 PM2.5 轉換為浮點數
                        "pm10": _number(record.get("pm10")),  # 將 PM10 轉換為浮點數
                        "o3": _number(record.get("o3")),  # 將 O3 轉換為浮點數
                        "no2": _number(record.get("no2")),  # 將 NO2 轉換為浮點數
                        "so2": _number(record.get("so2")),  # 將 SO2 轉換為浮點數
                        "co": _number(record.get("co")),  # 將 CO 轉換為浮點數
                        "status": record.get("status") or None,
                        "pollutant": record.get("pollutant") or None,
                        "publishtime": record.get("publishtime", "N/A")  # 保留時間作為文字
                    }
            raise UpdateFailed(f"station {station} not in response")
        except UpdateFailed:
            raise
        except Exception as e:
            raise UpdateFailed(f"{type(e).__name__} while fetching station {station}") from None
