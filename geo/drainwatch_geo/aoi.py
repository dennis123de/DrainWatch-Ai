"""Helpers for validating project AOI GeoJSON."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from shapely.geometry.base import BaseGeometry


def load_aoi_geometry(aoi_path: Path) -> BaseGeometry:
    """Load a Polygon or MultiPolygon AOI from GeoJSON in EPSG:4326."""
    from shapely.geometry import shape
    from shapely.ops import unary_union

    document = json.loads(aoi_path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise TypeError(f"{aoi_path} must contain a GeoJSON object")
    if document.get("type") == "FeatureCollection":
        features = document.get("features", [])
        if not isinstance(features, list):
            raise ValueError(f"{aoi_path} FeatureCollection must contain a features array")
        if any(not isinstance(feature, dict) for feature in features):
            raise ValueError(f"{aoi_path} FeatureCollection contains an invalid feature")
        geometries = [feature.get("geometry") for feature in features]
    elif document.get("type") == "Feature":
        geometries = [document.get("geometry")]
    else:
        geometries = [document]

    if not geometries or any(geometry is None for geometry in geometries):
        raise ValueError(f"{aoi_path} must contain at least one geometry")

    parsed = [shape(geometry) for geometry in geometries]
    if any(geometry.geom_type not in {"Polygon", "MultiPolygon"} for geometry in parsed):
        raise ValueError(f"{aoi_path} must contain Polygon or MultiPolygon geometry")

    aoi = unary_union(parsed)
    if aoi.is_empty or not aoi.is_valid:
        raise ValueError(f"{aoi_path} contains an empty or invalid AOI geometry")

    min_lon, min_lat, max_lon, max_lat = aoi.bounds
    if not all(math.isfinite(value) for value in aoi.bounds):
        raise ValueError(f"{aoi_path} contains non-finite coordinates")
    if min_lon < -180 or max_lon > 180 or min_lat < -90 or max_lat > 90:
        raise ValueError(f"{aoi_path} coordinates must be longitude/latitude in EPSG:4326")

    return aoi
