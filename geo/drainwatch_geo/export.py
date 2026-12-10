"""Validate exported GeoJSON layers consumed by the backend."""

from __future__ import annotations

import json
import math
from pathlib import Path


def _load_features(path: Path) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Required GeoJSON export not found: {path}")
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise TypeError(f"Invalid GeoJSON FeatureCollection: {path}")
    features = document.get("features")
    if document.get("type") != "FeatureCollection" or not isinstance(features, list):
        raise ValueError(f"Invalid GeoJSON FeatureCollection: {path}")
    return features


def export_outputs(out_dir: Path) -> list[Path]:
    """Validate drains and zones GeoJSON required by the backend loader."""
    drains_path = out_dir / "drains.geojson"
    zones_path = out_dir / "zones.geojson"
    drains = _load_features(drains_path)
    zones = _load_features(zones_path)
    if not drains or not zones:
        raise ValueError("Drains and zones GeoJSON exports must both contain features")

    for feature in drains:
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        if geometry.get("type") != "Point":
            raise ValueError("Every drain export feature must have Point geometry")
        for field in ("id", "homes_exposed", "criticality", "catchment_id", "mock"):
            if field not in properties:
                raise ValueError(f"Drain export is missing required property: {field}")
        criticality = properties["criticality"]
        if (
            not isinstance(criticality, (int, float))
            or not math.isfinite(criticality)
            or not 0 <= criticality <= 1
            or not isinstance(properties["homes_exposed"], int)
            or properties["homes_exposed"] < 0
            or not isinstance(properties["mock"], bool)
        ):
            raise ValueError("Drain criticality must be [0,1] and homes_exposed non-negative")

    for feature in zones:
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        if geometry.get("type") not in {"Polygon", "MultiPolygon"}:
            raise ValueError("Every zone export feature must have polygon geometry")
        for field in ("id", "catchment_id", "homes_exposed", "drain_count", "risk", "mock"):
            if field not in properties:
                raise ValueError(f"Zone export is missing required property: {field}")
        risk = properties["risk"]
        if (
            not isinstance(risk, (int, float))
            or not math.isfinite(risk)
            or not 0 <= risk <= 100
            or not isinstance(properties["homes_exposed"], int)
            or properties["homes_exposed"] < 0
            or not isinstance(properties["drain_count"], int)
            or properties["drain_count"] < 0
            or not isinstance(properties["mock"], bool)
        ):
            raise ValueError("Zone risk must be [0,100] with non-negative integer counts")

    expected = [drains_path, zones_path]
    print(f"Validated backend GeoJSON exports: {[path.name for path in expected]}")
    return expected
