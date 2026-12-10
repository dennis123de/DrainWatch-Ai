"""Tests for per-drain exposure and criticality export."""

import json
from pathlib import Path

import numpy as np
import pytest

from drainwatch_geo.criticality import compute_criticality
from drainwatch_geo.export import export_outputs


def _feature(geometry: dict, properties: dict | None = None) -> dict:
    return {
        "type": "Feature",
        "geometry": geometry,
        "properties": properties or {},
    }


def _write_collection(path: Path, features: list[dict]) -> None:
    path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}),
        encoding="utf-8",
    )


def _point(longitude: float, latitude: float) -> dict:
    return {"type": "Point", "coordinates": [longitude, latitude]}


def _polygon(min_lon: float, min_lat: float, max_lon: float, max_lat: float) -> dict:
    return {
        "type": "Polygon",
        "coordinates": [
            [
                [min_lon, min_lat],
                [max_lon, min_lat],
                [max_lon, max_lat],
                [min_lon, max_lat],
                [min_lon, min_lat],
            ]
        ],
    }


def _make_inputs(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    rasterio = pytest.importorskip("rasterio")
    from pyproj import Transformer
    from rasterio.transform import from_bounds, rowcol

    drains_path = tmp_path / "drains.geojson"
    buildings_path = tmp_path / "buildings.geojson"
    catchments_path = tmp_path / "catchments.geojson"
    dem_path = tmp_path / "dem.tif"
    catchment_a = _polygon(3.349, 6.489, 3.3515, 6.493)
    catchment_b = _polygon(3.352, 6.489, 3.355, 6.493)
    drains = [
        _feature(_point(3.350, 6.490), {"id": "DRN-A", "mock": False}),
        _feature(_point(3.353, 6.490), {"id": "DRN-B", "mock": False}),
        _feature(_point(3.35175, 6.490), {"id": "DRN-OUTSIDE", "mock": False}),
    ]
    building_coords = [
        (3.3502, 6.4902, 9.0),
        (3.3510, 6.4904, 11.5),
        (3.3513, 6.4910, 13.0),
        (3.3532, 6.4902, 8.0),
        (3.3540, 6.4910, 13.0),
    ]
    buildings = [
        _feature(
            _polygon(lon - 0.00001, lat - 0.00001, lon + 0.00001, lat + 0.00001),
            {"id": f"BLD-{index}", "mock": False},
        )
        for index, (lon, lat, _) in enumerate(building_coords, start=1)
    ]
    _write_collection(drains_path, drains)
    _write_collection(buildings_path, buildings)
    _write_collection(
        catchments_path,
        [
            _feature(catchment_a, {"id": "CAT-A", "name": "Basin A", "mock": False}),
            _feature(catchment_b, {"id": "CAT-B", "name": "Basin B", "mock": False}),
        ],
    )

    min_lon, min_lat, max_lon, max_lat = 3.349, 6.489, 3.355, 6.493
    transformer = Transformer.from_crs("EPSG:4326", "EPSG:32631", always_xy=True)
    projected_bounds = transformer.transform_bounds(
        min_lon, min_lat, max_lon, max_lat, densify_pts=21
    )
    width = height = 300
    transform = from_bounds(*projected_bounds, width, height)
    raster = np.full((height, width), 10, dtype=np.float32)
    elevations = [
        (3.350, 6.490, 10.0),
        (3.353, 6.490, 10.0),
        (3.35175, 6.490, 10.0),
        *building_coords,
    ]
    for longitude, latitude, elevation in elevations:
        x, y = transformer.transform(longitude, latitude)
        row, column = rowcol(transform, x, y)
        raster[row, column] = elevation
    with rasterio.open(
        dem_path,
        "w",
        driver="GTiff",
        width=width,
        height=height,
        count=1,
        dtype="float32",
        crs="EPSG:32631",
        transform=transform,
        nodata=-32768,
    ) as dataset:
        dataset.write(raster, 1)

    return drains_path, buildings_path, catchments_path, dem_path


def test_criticality_writes_estimated_drain_and_zone_outputs(tmp_path) -> None:
    drains, buildings, catchments, dem = _make_inputs(tmp_path)
    out_dir = tmp_path / "processed"

    drains_output, zones_output = compute_criticality(
        drains, buildings, catchments, dem, 2.0, out_dir
    )
    drain_features = json.loads(drains_output.read_text(encoding="utf-8"))["features"]
    zone_features = json.loads(zones_output.read_text(encoding="utf-8"))["features"]
    by_id = {feature["properties"]["id"]: feature["properties"] for feature in drain_features}

    assert (drains_output, zones_output) == (
        out_dir / "drains.geojson",
        out_dir / "zones.geojson",
    )
    assert by_id["DRN-A"]["catchment_id"] == "CAT-A"
    assert by_id["DRN-A"]["homes_exposed"] == 2
    assert by_id["DRN-A"]["criticality"] == 1.0
    assert by_id["DRN-B"]["catchment_id"] == "CAT-B"
    assert by_id["DRN-B"]["homes_exposed"] == 1
    assert by_id["DRN-B"]["criticality"] == 0.5
    assert by_id["DRN-OUTSIDE"]["catchment_id"] is None
    assert by_id["DRN-OUTSIDE"]["homes_exposed"] == 0
    assert by_id["DRN-OUTSIDE"]["criticality"] == 0
    assert all(properties["homes_exposed_is_estimate"] for properties in by_id.values())

    zones = {feature["properties"]["id"]: feature["properties"] for feature in zone_features}
    assert zones["CAT-A"]["homes_exposed"] == 2
    assert zones["CAT-A"]["drain_count"] == 1
    assert zones["CAT-A"]["risk"] == 100
    assert zones["CAT-B"]["homes_exposed"] == 1
    assert zones["CAT-B"]["risk"] == 50
    assert export_outputs(out_dir) == [drains_output, zones_output]


def test_criticality_threshold_changes_included_buildings(tmp_path) -> None:
    drains, buildings, catchments, dem = _make_inputs(tmp_path)

    narrow_output, _ = compute_criticality(
        drains, buildings, catchments, dem, 1.0, tmp_path / "narrow"
    )
    wide_output, _ = compute_criticality(drains, buildings, catchments, dem, 2.0, tmp_path / "wide")
    narrow = {
        feature["properties"]["id"]: feature["properties"]["homes_exposed"]
        for feature in json.loads(narrow_output.read_text(encoding="utf-8"))["features"]
    }
    wide = {
        feature["properties"]["id"]: feature["properties"]["homes_exposed"]
        for feature in json.loads(wide_output.read_text(encoding="utf-8"))["features"]
    }

    assert narrow["DRN-A"] == 1
    assert wide["DRN-A"] == 2


def test_criticality_rejects_nonpositive_elevation_threshold(tmp_path) -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        compute_criticality(
            tmp_path / "drains.geojson",
            tmp_path / "buildings.geojson",
            tmp_path / "catchments.geojson",
            tmp_path / "dem.tif",
            0.0,
            tmp_path,
        )
