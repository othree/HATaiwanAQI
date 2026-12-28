"""空氣品質預報 (aqf_p_01) 與沙塵預報 (sandst_p_01)。"""
import logging
import re
from datetime import timedelta

import requests
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.util import dt as dt_util

from .config_flow import CITY_STATION_OPTIONS
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
BASE_URL = "https://data.moenv.gov.tw/api/v2/"
AREAS = {
    "北部": "基隆市 臺北市 新北市 桃園市",
    "竹苗": "新竹市 新竹縣 苗栗縣",
    "中部": "臺中市 彰化縣 南投縣",
    "雲嘉南": "雲林縣 嘉義市 嘉義縣 臺南市",
    "高屏": "高雄市 屏東縣",
    "宜蘭": "宜蘭縣",
    "花東": "花蓮縣 臺東縣",
    "馬祖": "連江縣",
    "金門": "金門縣",
    "澎湖": "澎湖縣",
}


def station_area(station):
    """Return the forecast area that contains a station."""
    for label, name in CITY_STATION_OPTIONS.items():
        if name == station:
            county = label.split("-")[0]
            for area, counties in AREAS.items():
                if county in counties.split():
                    return area
    return None


def _records(data):
    records = data.get("records") if isinstance(data, dict) else data
    if not isinstance(records, list):
        raise ValueError("unexpected response format")
    return [{str(k).lower(): v for k, v in r.items()} for r in records]


def _date(value):
    """Normalise 2026/1/2, 2026-01-02 00:00 and 20260102 to 2026-01-02."""
    text = str(value or "")
    m = re.match(r"(\d{4})\D(\d{1,2})\D(\d{1,2})", text) or re.match(
        r"(\d{4})(\d{2})(\d{2})", text
    )
    return f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}" if m else None


def _sort_key(value):
    """Sort timestamps whose separators or zero padding may differ."""
    return tuple(int(n) for n in re.findall(r"\d+", str(value or "")))


def _aqi(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def parse_forecast(records, area):
    """Return the newest forecast of each day for one area."""
    rows = [r for r in records if area and area in str(r.get("area", ""))]
    if not rows:
        raise UpdateFailed(f"area {area} not in forecast")
    days = {}
    for r in rows:
        day = _date(r.get("forecastdate"))
        if day:
            days.setdefault(day, []).append(r)
    result = []
    for day in sorted(days):
        newest = max(_sort_key(r.get("publishtime")) for r in days[day])
        items = [r for r in days[day] if _sort_key(r.get("publishtime")) == newest]
        whole = [r for r in items if re.search("[全整]", str(r.get("timeperiod") or ""))]
        # 沒有「整日」時取當天各時段的最高值
        pick = max(whole or items, key=lambda r: _aqi(r.get("aqi")) or -1)
        result.append(
            {
                "date": day,
                "aqi": _aqi(pick.get("aqi")),
                "pollutant": pick.get("majorpollutant") or None,
                "period": pick.get("timeperiod"),
            }
        )
    latest = max(rows, key=lambda r: _sort_key(r.get("publishtime")))
    return {
        "days": result,
        "publishtime": latest.get("publishtime"),
        "content": str(latest.get("content") or "")[:2000],
    }


def parse_dust(records):
    """Return the latest dust bulletin."""
    if not records:
        return {}
    r = max(records, key=lambda r: _sort_key(r.get("publishtime")))
    return {
        "subject": str(r.get("subject") or "").strip()[:250],
        "content": str(r.get("content") or "").strip()[:2000],
        "publishtime": r.get("publishtime"),
    }


class MoenvCoordinator(DataUpdateCoordinator):
    """Fetch one dataset."""

    def __init__(self, hass, config_entry, dataset, parser):
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN} {dataset}",
            update_interval=timedelta(hours=1),
        )
        self._dataset = dataset
        self._parser = parser
        self._api_key = config_entry.data["api_key"]

    def _fetch(self):
        try:
            response = requests.get(
                BASE_URL + self._dataset,
                params={"language": "zh", "limit": 1000, "api_key": self._api_key},
                timeout=30,
            )
            response.raise_for_status()
            return self._parser(_records(response.json()))
        except UpdateFailed:
            raise
        except Exception as err:  # 例外訊息可能含金鑰，只留類型
            raise UpdateFailed(f"{type(err).__name__} fetching {self._dataset}") from None

    async def _async_update_data(self):
        return await self.hass.async_add_executor_job(self._fetch)


class ForecastSensor(CoordinatorEntity, SensorEntity):
    """AQI forecast for today + offset days."""

    _attr_icon = "mdi:weather-hazy"

    def __init__(self, coordinator, station, area, offset, label):
        super().__init__(coordinator)
        self._offset = offset
        self._attr_name = f"空品預報 {label} ({area})"
        self._attr_unique_id = f"taiwan_aqi_forecast_{offset}_{station}"
        self.entity_id = f"sensor.moenv_aqi_forecast_day{offset}"

    def _day(self):
        target = (dt_util.now() + timedelta(days=self._offset)).date().isoformat()
        days = (self.coordinator.data or {}).get("days", [])
        return next((d for d in days if d["date"] == target), None)

    @property
    def native_value(self):
        day = self._day()
        return day["aqi"] if day else None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        attrs = {**(self._day() or {}), "publishtime": data.get("publishtime")}
        if self._offset == 0:
            # API 也會回傳過去幾天，只留今天以後
            today = dt_util.now().date().isoformat()
            attrs["forecast"] = [d for d in data.get("days", []) if d["date"] >= today]
            attrs["content"] = data.get("content")
        return attrs


class DustSensor(CoordinatorEntity, SensorEntity):
    """Latest dust bulletin."""

    _attr_icon = "mdi:weather-dust"
    _attr_name = "沙塵預報"

    def __init__(self, coordinator, station):
        super().__init__(coordinator)
        self._attr_unique_id = f"taiwan_aqi_dust_{station}"
        self.entity_id = "sensor.moenv_dust_forecast"

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get("subject") or None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        return {"publishtime": data.get("publishtime"), "content": data.get("content")}


async def async_forecast_entities(hass, config_entry):
    """Create the forecast coordinators and entities."""
    station = config_entry.data["station"]
    area = station_area(station)
    forecast = MoenvCoordinator(
        hass, config_entry, "aqf_p_01", lambda r: parse_forecast(r, area)
    )
    dust = MoenvCoordinator(hass, config_entry, "sandst_p_01", parse_dust)
    # 失敗時實體顯示為無法使用，不影響即時 AQI
    await forecast.async_refresh()
    await dust.async_refresh()
    labels = ["今天", "明天", "後天", "大後天"]
    return [
        ForecastSensor(forecast, station, area, i, label)
        for i, label in enumerate(labels)
    ] + [DustSensor(dust, station)]
