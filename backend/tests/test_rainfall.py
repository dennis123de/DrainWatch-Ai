"""Tests for rainfall forecast caching and fallbacks."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import RainfallSnapshot
from app.services import rainfall

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


@pytest.fixture
def live_rainfall_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'rainfall.db'}")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    monkeypatch.setattr(rainfall, "SessionLocal", session_factory)
    monkeypatch.setattr(
        rainfall,
        "get_settings",
        lambda: SimpleNamespace(DEMO_MODE="live", DATA_DIR=DATA_DIR),
    )
    yield session_factory
    engine.dispose()


def _open_meteo_payload() -> dict:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    times = [
        (start + timedelta(hours=hour)).isoformat().replace("+00:00", "Z") for hour in range(72)
    ]
    return {"hourly": {"time": times, "precipitation": [0.5] * 72}}


class _Response:
    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict:
        return _open_meteo_payload()


def test_successful_forecast_is_cached(live_rainfall_db, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0

    def get_forecast(*args, **kwargs):
        nonlocal calls
        calls += 1
        return _Response()

    monkeypatch.setattr(rainfall.httpx, "get", get_forecast)

    first = rainfall.fetch_rainfall()
    second = rainfall.fetch_rainfall()

    assert calls == 1
    assert first.source == "open-meteo"
    assert first.mock is False
    assert len(first.hourly) == 24
    assert first.total_24h_mm == 12.0
    assert first.total_72h_mm == 36.0
    assert second == first
    with live_rainfall_db() as db:
        assert db.query(RainfallSnapshot).count() == 1


def test_failed_request_uses_stale_cached_forecast(
    live_rainfall_db, monkeypatch: pytest.MonkeyPatch
) -> None:
    cached_at = datetime.now(UTC) - timedelta(hours=1)
    hourly_json = json.dumps([{"t": "2026-01-01T00:00:00Z", "mm": 2.0}])
    with live_rainfall_db() as db:
        db.add(
            RainfallSnapshot(
                lat=6.5,
                lon=3.35,
                source="open-meteo",
                total_24h_mm=2.0,
                total_72h_mm=2.0,
                hourly_json=hourly_json,
                fetched_at=cached_at,
            )
        )
        db.commit()

    def fail_request(*args, **kwargs):
        request = httpx.Request("GET", "https://api.open-meteo.com")
        raise httpx.ConnectError("offline", request=request)

    monkeypatch.setattr(rainfall.httpx, "get", fail_request)

    result = rainfall.fetch_rainfall()

    assert result.source == "open-meteo"
    assert result.mock is False
    assert result.total_24h_mm == 2.0
    assert result.hourly[0].mm == 2.0


def test_failed_request_without_cache_uses_sample_data(
    live_rainfall_db, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_request(*args, **kwargs):
        request = httpx.Request("GET", "https://api.open-meteo.com")
        raise httpx.ConnectError("offline", request=request)

    monkeypatch.setattr(rainfall.httpx, "get", fail_request)

    result = rainfall.fetch_rainfall()
    sample = rainfall.load_sample_rainfall()

    assert result == sample
    assert result.mock is True
