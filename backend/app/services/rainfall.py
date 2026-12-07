"""Rainfall forecast service with Open-Meteo client and mock/offline fallback."""

import json
from datetime import UTC, datetime

import httpx

from app.config import get_settings
from app.schemas import HourlyRain, RainfallOut


def load_sample_rainfall() -> RainfallOut:
    settings = get_settings()
    sample_path = settings.DATA_DIR / "sample" / "rainfall.json"
    data = json.loads(sample_path.read_text(encoding="utf-8"))
    return RainfallOut(**data)


def fetch_rainfall(lat: float = 6.5, lon: float = 3.35) -> RainfallOut:
    settings = get_settings()
    if settings.DEMO_MODE == "mock":
        return load_sample_rainfall()

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "precipitation",
        "forecast_days": 3,
        "timezone": "UTC",
    }
    try:
        resp = httpx.get(url, params=params, timeout=5.0)
        resp.raise_for_status()
        payload = resp.json()
        times = payload["hourly"]["time"]
        mm_vals = payload["hourly"]["precipitation"]
        hourly = [HourlyRain(t=t, mm=float(m)) for t, m in zip(times[:24], mm_vals[:24])]
        return RainfallOut(
            source="open-meteo",
            mock=False,
            fetched_at=datetime.now(UTC).isoformat(),
            hourly=hourly,
            total_24h_mm=round(sum(mm_vals[:24]), 1),
            total_72h_mm=round(sum(mm_vals[:72]), 1),
        )
    except (httpx.HTTPError, KeyError, ValueError, TypeError):
        return load_sample_rainfall()
