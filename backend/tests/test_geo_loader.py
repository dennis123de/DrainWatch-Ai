"""Tests for selecting and serving mock versus processed geo data."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api import drains as drains_api
from app.api import zones as zones_api
from app.db import Base
from app.models import Drain
from app.seed import seed as seed_module
from app.services import data_scope, geo_loader


def _write_collection(path: Path, features: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}),
        encoding="utf-8",
    )


def _drain_feature(drain_id: str, *, mock: bool, catchment_id: str = "CAT-001") -> dict:
    return {
        "type": "Feature",
        "properties": {
            "id": drain_id,
            "name": f"{drain_id} inlet",
            "severity": None,
            "blockage_type": "none",
            "confidence": 0.0,
            "homes_exposed": 12,
            "criticality": 0.8,
            "catchment_id": catchment_id,
            "status": "unverified",
            "last_report_at": None,
            "mock": mock,
        },
        "geometry": {"type": "Point", "coordinates": [3.35, 6.49]},
    }


def _zone_feature() -> dict:
    return {
        "type": "Feature",
        "properties": {
            "id": "CAT-001",
            "catchment_id": "CAT-001",
            "name": "Real basin",
            "homes_exposed": 12,
            "drain_count": 1,
            "risk": 80.0,
            "mock": False,
        },
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[3.34, 6.48], [3.36, 6.48], [3.36, 6.50], [3.34, 6.50], [3.34, 6.48]]],
        },
    }


def _set_settings(monkeypatch, settings: SimpleNamespace) -> None:
    monkeypatch.setattr(geo_loader, "get_settings", lambda: settings)
    monkeypatch.setattr(seed_module, "get_settings", lambda: settings)
    monkeypatch.setattr(data_scope, "get_settings", lambda: settings)


def test_geo_loader_uses_samples_only_in_mock_mode(tmp_path, monkeypatch) -> None:
    settings = SimpleNamespace(DEMO_MODE="mock", DATA_DIR=tmp_path)
    _set_settings(monkeypatch, settings)
    _write_collection(
        tmp_path / "sample" / "drains.geojson",
        [_drain_feature("DRN-MOCK", mock=True)],
    )
    _write_collection(
        tmp_path / "sample" / "zones.geojson",
        [_zone_feature()],
    )
    _write_collection(
        tmp_path / "processed" / "drains.geojson",
        [_drain_feature("DRN-REAL", mock=False)],
    )
    _write_collection(tmp_path / "processed" / "zones.geojson", [_zone_feature()])

    assert geo_loader.load_drains_geojson()["features"][0]["properties"]["id"] == "DRN-MOCK"
    settings.DEMO_MODE = "live"
    assert geo_loader.load_drains_geojson()["features"][0]["properties"]["id"] == "DRN-REAL"
    assert geo_loader.load_zones_geojson()["features"][0]["properties"]["mock"] is False


def test_non_mock_geo_loader_fails_instead_of_falling_back_to_samples(
    tmp_path, monkeypatch
) -> None:
    settings = SimpleNamespace(DEMO_MODE="live", DATA_DIR=tmp_path)
    _set_settings(monkeypatch, settings)
    _write_collection(
        tmp_path / "sample" / "drains.geojson",
        [_drain_feature("DRN-MOCK", mock=True)],
    )

    with pytest.raises(FileNotFoundError, match="Real geo data is required"):
        geo_loader.load_drains_geojson()


def test_committed_live_aoi_layers_are_provisional_real_data(monkeypatch) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    settings = SimpleNamespace(DEMO_MODE="live", DATA_DIR=repo_root / "data")
    _set_settings(monkeypatch, settings)

    drains = geo_loader.load_drains_geojson()["features"]
    zones = geo_loader.load_zones_geojson()["features"]

    assert len(drains) >= 30
    assert all(feature["properties"]["mock"] is False for feature in drains)
    assert all(
        feature["properties"]["verification_status"] == "provisional_osm_derived"
        for feature in drains
    )
    assert len(zones) >= 1
    assert all(feature["properties"]["mock"] is False for feature in zones)


def test_live_mode_seeds_real_drains_and_routes_hide_stale_mocks(tmp_path, monkeypatch) -> None:
    settings = SimpleNamespace(DEMO_MODE="mock", DATA_DIR=tmp_path)
    _set_settings(monkeypatch, settings)
    _write_collection(
        tmp_path / "sample" / "drains.geojson",
        [_drain_feature("DRN-MOCK", mock=True)],
    )
    _write_collection(
        tmp_path / "processed" / "drains.geojson",
        [_drain_feature("DRN-REAL", mock=False)],
    )
    _write_collection(tmp_path / "processed" / "zones.geojson", [_zone_feature()])

    engine = create_engine(f"sqlite:///{tmp_path / 'geo.db'}")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    with session_factory() as db:
        assert seed_module.seed_database(db) == 1
        settings.DEMO_MODE = "live"
        assert seed_module.seed_database(db) == 1
        assert db.query(Drain).count() == 2
        monkeypatch.setattr(
            drains_api,
            "fetch_rainfall",
            lambda *_args: SimpleNamespace(total_24h_mm=0.0),
        )
        monkeypatch.setattr(
            zones_api,
            "fetch_rainfall",
            lambda *_args: SimpleNamespace(total_24h_mm=0.0),
        )

        drains = drains_api.list_drains(sort="risk", limit=100, db=db)
        zones = zones_api.get_zones(db)

    engine.dispose()
    assert [drain.id for drain in drains] == ["DRN-REAL"]
    assert drains[0].mock is False
    assert drains[0].last_report_at is None
    assert zones["features"][0]["properties"]["id"] == "CAT-001"
    assert zones["features"][0]["properties"]["drain_count"] == 1
