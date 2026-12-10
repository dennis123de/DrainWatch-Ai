"""Per-drain building exposure and provisional criticality estimates."""

from __future__ import annotations

import json
import math
from copy import deepcopy
from pathlib import Path

CRITICALITY_METHOD = (
    "building-footprint proxy within provisional D8 catchment and relative-elevation threshold"
)


def _read_collection(path: Path, label: str) -> tuple[dict, list[dict]]:
    document = json.loads(path.read_text(encoding="utf-8"))
    if (
        not isinstance(document, dict)
        or document.get("type") != "FeatureCollection"
        or not isinstance(document.get("features"), list)
    ):
        raise ValueError(f"{label} must be a GeoJSON FeatureCollection: {path}")
    return document, document["features"]


def _sample_elevations(dem, project, coordinates: list[tuple[float, float]]) -> list[float | None]:
    import numpy as np

    projected = [project(longitude, latitude) for longitude, latitude in coordinates]
    elevations = []
    for sample in dem.sample(projected, masked=True):
        value = sample[0]
        if np.ma.is_masked(value) or not np.isfinite(value):
            elevations.append(None)
        else:
            elevations.append(float(value))
    return elevations


def _write_collection(path: Path, document: dict) -> None:
    path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def compute_criticality(
    drains_path: Path,
    buildings_path: Path,
    catchments_path: Path,
    dem_path: Path,
    rel_elev_m: float,
    out_dir: Path,
) -> tuple[Path, Path]:
    """Estimate per-drain exposed building footprints and write drains/zones GeoJSON."""
    if not math.isfinite(rel_elev_m) or rel_elev_m <= 0:
        raise ValueError("Relative-elevation threshold must be greater than zero")
    for label, path in (
        ("Drains", drains_path),
        ("Building footprints", buildings_path),
        ("Catchments", catchments_path),
        ("Clipped DEM", dem_path),
    ):
        if not path.is_file():
            raise FileNotFoundError(f"{label} not found: {path}")

    try:
        import rasterio
        from pyproj import Transformer
        from shapely.geometry import Point, shape
    except ImportError as exc:
        raise RuntimeError(
            "Criticality requires the geo spatial extra; install with "
            '`python -m pip install -e "./geo[spatial]"`.'
        ) from exc

    drains_document, drain_features = _read_collection(drains_path, "Drains")
    _, building_features = _read_collection(buildings_path, "Building footprints")
    _, catchment_features = _read_collection(catchments_path, "Catchments")
    if not drain_features:
        raise ValueError("Drains FeatureCollection contains no features")
    if not catchment_features:
        raise ValueError("Catchments FeatureCollection contains no features")

    catchments = []
    for feature in catchment_features:
        properties = feature.get("properties") or {}
        catchment_id = properties.get("id")
        geometry = shape(feature["geometry"])
        if not catchment_id or geometry.geom_type not in {"Polygon", "MultiPolygon"}:
            raise ValueError("Each catchment must have an id and polygon geometry")
        catchments.append((str(catchment_id), geometry))

    building_points = []
    for index, feature in enumerate(building_features):
        geometry = shape(feature["geometry"])
        if geometry.is_empty:
            continue
        point = geometry.representative_point()
        building_points.append((index, point.x, point.y))

    drain_points = []
    for feature in drain_features:
        geometry = shape(feature["geometry"])
        if geometry.geom_type != "Point" or geometry.is_empty:
            raise ValueError("Every drain feature must have Point geometry")
        longitude, latitude = geometry.coords[0]
        if not math.isfinite(longitude) or not math.isfinite(latitude):
            raise ValueError("Drain coordinates must be finite")
        drain_points.append((longitude, latitude))

    with rasterio.open(dem_path) as dem:
        if dem.crs is None or not dem.crs.is_projected:
            raise ValueError(f"DEM must have a projected CRS: {dem_path}")
        if dem.crs.linear_units.lower() not in {"metre", "meter"}:
            raise ValueError(f"DEM must use metre units: {dem_path}")
        project = Transformer.from_crs("EPSG:4326", dem.crs, always_xy=True).transform
        building_elevations = _sample_elevations(
            dem,
            project,
            [(longitude, latitude) for _, longitude, latitude in building_points],
        )
        drain_elevations = _sample_elevations(dem, project, drain_points)

    buildings_by_catchment: dict[str, list[tuple[int, float | None]]] = {}
    for (building_index, longitude, latitude), elevation in zip(
        building_points, building_elevations, strict=True
    ):
        point = Point(longitude, latitude)
        catchment = next(
            (catchment_id for catchment_id, geometry in catchments if geometry.covers(point)),
            None,
        )
        if catchment is not None:
            buildings_by_catchment.setdefault(catchment, []).append((building_index, elevation))

    drain_indices_by_catchment: dict[str, list[int]] = {}
    exposed_buildings_by_catchment: dict[str, set[int]] = {}
    homes_exposed = []
    for drain_index, (feature, coordinate, drain_elevation) in enumerate(
        zip(drain_features, drain_points, drain_elevations, strict=True)
    ):
        point = Point(coordinate)
        catchment_id = next(
            (catchment_id for catchment_id, geometry in catchments if geometry.covers(point)),
            None,
        )
        exposed = set()
        if catchment_id is not None and drain_elevation is not None:
            exposed = {
                building_index
                for building_index, building_elevation in buildings_by_catchment.get(
                    catchment_id, []
                )
                if building_elevation is not None
                and building_elevation - drain_elevation <= rel_elev_m
            }
        homes_exposed.append(len(exposed))
        properties = feature.get("properties")
        if not isinstance(properties, dict):
            properties = {}
            feature["properties"] = properties
        properties.update(
            {
                "catchment_id": catchment_id,
                "homes_exposed": len(exposed),
                "criticality": 0.0,
                "homes_exposed_is_estimate": True,
                "criticality_method": CRITICALITY_METHOD,
            }
        )
        if catchment_id is not None:
            drain_indices_by_catchment.setdefault(catchment_id, []).append(drain_index)
            exposed_buildings_by_catchment.setdefault(catchment_id, set()).update(exposed)

    maximum_exposure = max(homes_exposed, default=0)
    for feature, count in zip(drain_features, homes_exposed, strict=True):
        feature["properties"]["criticality"] = (
            round(count / maximum_exposure, 4) if maximum_exposure else 0.0
        )

    zones_document = {
        "type": "FeatureCollection",
        "name": "Provisional criticality zones",
        "method": CRITICALITY_METHOD,
        "relative_elevation_threshold_m_estimate": rel_elev_m,
        "features": [],
    }
    for catchment_feature in catchment_features:
        catchment_id = str(catchment_feature["properties"]["id"])
        drain_indices = drain_indices_by_catchment.get(catchment_id, [])
        criticalities = [
            drain_features[index]["properties"]["criticality"] for index in drain_indices
        ]
        zone = deepcopy(catchment_feature)
        properties = zone.get("properties")
        if not isinstance(properties, dict):
            properties = {}
            zone["properties"] = properties
        properties.update(
            {
                "catchment_id": catchment_id,
                "homes_exposed": len(exposed_buildings_by_catchment.get(catchment_id, set())),
                "drain_count": len(drain_indices),
                "criticality": round(sum(criticalities) / len(criticalities), 4)
                if criticalities
                else 0.0,
                "risk": round(100 * sum(criticalities) / len(criticalities), 1)
                if criticalities
                else 0.0,
                "risk_method": "mean normalized per-drain criticality; estimate only",
                "estimate_note": "Building footprints and provisional D8 catchments are proxies",
                "mock": False,
            }
        )
        zones_document["features"].append(zone)

    drains_document["criticality_method"] = CRITICALITY_METHOD
    drains_document["relative_elevation_threshold_m_estimate"] = rel_elev_m
    drains_document["building_footprints_sampled"] = len(building_points)
    drains_document["building_elevation_samples_skipped"] = sum(
        elevation is None for elevation in building_elevations
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    drains_output = out_dir / "drains.geojson"
    zones_output = out_dir / "zones.geojson"
    _write_collection(drains_output, drains_document)
    _write_collection(zones_output, zones_document)
    print(
        f"Wrote criticality for {len(drain_features)} drain candidates and "
        f"{len(catchment_features)} provisional zones to {out_dir}"
    )
    return drains_output, zones_output
