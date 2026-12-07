"""Rainfall forecast service with caching and offline fallback."""

import json
import logging
import math
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.models import RainfallSnapshot
from app.schemas import HourlyRain, RainfallOut

logger = logging.getLogger(__name__)
_CACHE_TTL = timedelta(minutes=30)


def load_sample_rainfall() -> RainfallOut:
    settings = get_settings()
    sample_path = settings.DATA_DIR / "sample" / "rainfall.json"
    data = json.loads(sample_path.read_text(encoding="utf-8"))
    return RainfallOut(**data)


def _snapshot_to_out(snapshot: RainfallSnapshot) -> RainfallOut:
    hourly_data = json.loads(snapshot.hourly_json)
    fetched_at = snapshot.fetched_at
    if fetched_at.tzinfo is None:
        fetched_at = fetched_at.replace(tzinfo=UTC)
    else:
        fetched_at = fetched_at.astimezone(UTC)

    return RainfallOut(
        source=snapshot.source,
        mock=False,
        fetched_at=fetched_at.isoformat(),
        hourly=[HourlyRain(**point) for point in hourly_data],
        total_24h_mm=snapshot.total_24h_mm,
        total_72h_mm=snapshot.total_72h_mm,
    )


def _fetch_open_meteo(lat: float, lon: float) -> RainfallOut:
    response = httpx.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "hourly": "precipitation",
            "forecast_days": 3,
            "timezone": "UTC",
        },
        timeout=5.0,
    )
    response.raise_for_status()
    hourly_data = response.json()["hourly"]
    times = hourly_data["time"]
    precipitation = hourly_data["precipitation"]
    if (
        not isinstance(times, list)
        or not isinstance(precipitation, list)
        or len(times) != len(precipitation)
        or len(times) < 72
        or not all(isinstance(value, str) for value in times[:72])
    ):
        raise ValueError("Open-Meteo returned an incomplete hourly forecast")

    values = [float(value) for value in precipitation[:72]]
    if not all(math.isfinite(value) and value >= 0 for value in values):
        raise ValueError("Open-Meteo returned invalid precipitation values")

    hourly = [HourlyRain(t=t, mm=value) for t, value in zip(times[:24], values[:24])]
    return RainfallOut(
        source="open-meteo",
        mock=False,
        fetched_at=datetime.now(UTC).isoformat(),
        hourly=hourly,
        total_24h_mm=round(sum(values[:24]), 1),
        total_72h_mm=round(sum(values), 1),
    )


def _find_snapshot(db: Session, lat: float, lon: float) -> RainfallSnapshot | None:
    return (
        db.query(RainfallSnapshot)
        .filter(RainfallSnapshot.lat == lat, RainfallSnapshot.lon == lon)
        .order_by(RainfallSnapshot.fetched_at.desc())
        .first()
    )


def _cache_snapshot(db: Session, lat: float, lon: float, forecast: RainfallOut) -> None:
    snapshot = _find_snapshot(db, lat, lon)
    if snapshot is None:
        snapshot = RainfallSnapshot(lat=lat, lon=lon)
        db.add(snapshot)

    snapshot.source = forecast.source
    snapshot.total_24h_mm = forecast.total_24h_mm
    snapshot.total_72h_mm = forecast.total_72h_mm
    snapshot.hourly_json = json.dumps([point.model_dump(mode="json") for point in forecast.hourly])
    snapshot.fetched_at = datetime.fromisoformat(forecast.fetched_at)
    db.commit()


def _is_fresh(snapshot: RainfallSnapshot, now: datetime) -> bool:
    fetched_at = snapshot.fetched_at
    if fetched_at.tzinfo is None:
        fetched_at = fetched_at.replace(tzinfo=UTC)
    return now - fetched_at <= _CACHE_TTL


def _cached_or_sample(snapshot: RainfallSnapshot | None) -> RainfallOut:
    if snapshot is not None:
        try:
            return _snapshot_to_out(snapshot)
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            logger.warning("Cached rainfall forecast is invalid; using sample data: %s", exc)
    return load_sample_rainfall()


def fetch_rainfall(lat: float = 6.5, lon: float = 3.35) -> RainfallOut:
    settings = get_settings()
    if settings.DEMO_MODE == "mock":
        return load_sample_rainfall()

    with SessionLocal() as db:
        cached = _find_snapshot(db, lat, lon)
        now = datetime.now(UTC)
        if cached is not None and _is_fresh(cached, now):
            try:
                return _snapshot_to_out(cached)
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                logger.warning("Cached rainfall forecast is invalid; refreshing: %s", exc)

        try:
            forecast = _fetch_open_meteo(lat, lon)
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            logger.warning("Open-Meteo forecast unavailable; using cached or sample data: %s", exc)
            return _cached_or_sample(cached)

        _cache_snapshot(db, lat, lon, forecast)
        return forecast
