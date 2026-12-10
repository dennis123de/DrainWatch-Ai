"""GeoJSON loader for drains and catchment zones."""

import json
from pathlib import Path

from app.config import get_settings


def _resolve_geo_file(filename: str) -> Path:
    settings = get_settings()
    processed = settings.DATA_DIR / "processed" / filename
    if settings.DEMO_MODE == "mock":
        return settings.DATA_DIR / "sample" / filename
    if not processed.is_file():
        raise FileNotFoundError(
            f"Real geo data is required when DEMO_MODE={settings.DEMO_MODE!r}: {processed}"
        )
    return processed


def load_drains_geojson() -> dict:
    path = _resolve_geo_file("drains.geojson")
    return json.loads(path.read_text(encoding="utf-8"))


def load_zones_geojson() -> dict:
    path = _resolve_geo_file("zones.geojson")
    return json.loads(path.read_text(encoding="utf-8"))
