"""Tests for live OSM drainage-candidate extraction."""

import io
import json
from pathlib import Path

import numpy as np
import pytest

from drainwatch_geo import drains

AOI_BOUNDS = (3.3461, 6.4858, 3.3636, 6.4926)


def _write_aoi(path: Path) -> None:
    min_lon, min_lat, max_lon, max_lat = AOI_BOUNDS
    geometry = {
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
    path.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [{"type": "Feature", "properties": {}, "geometry": geometry}],
            }
        ),
        encoding="utf-8",
    )


def _write_dem(path: Path) -> None:
    rasterio = pytest.importorskip("rasterio")
    from pyproj import Transformer
    from rasterio.transform import from_bounds

    projected_bounds = Transformer.from_crs(
        "EPSG:4326",
        "EPSG:32631",
        always_xy=True,
    ).transform_bounds(*AOI_BOUNDS, densify_pts=21)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=400,
        height=400,
        count=1,
        dtype="float32",
        crs="EPSG:32631",
        transform=from_bounds(*projected_bounds, 400, 400),
        nodata=-32768,
    ) as dataset:
        dataset.write(np.full((400, 400), 5, dtype=np.float32), 1)


def _osm_fixture(intersections: int = 31) -> bytes:
    elements = ['<osm version="0.6"><meta osm_base="2026-12-10T00:00:00Z"/>']
    junctions = []
    for index in range(intersections):
        junction_id = str(1000 + index)
        longitude = 3.347 + index * 0.0005
        latitude = 6.489
        junctions.append((junction_id, longitude, latitude))
        elements.extend(
            [
                f'<node id="{junction_id}" lon="{longitude}" lat="{latitude}"/>',
                f'<node id="{2000 + index}" lon="{longitude - 0.0001}" lat="{latitude}"/>',
                f'<node id="{3000 + index}" lon="{longitude + 0.0001}" lat="{latitude}"/>',
                f'<node id="{4000 + index}" lon="{longitude}" lat="{latitude - 0.0001}"/>',
                f'<node id="{5000 + index}" lon="{longitude}" lat="{latitude + 0.0001}"/>',
                (
                    f'<way id="{6000 + index}"><nd ref="{2000 + index}"/>'
                    f'<nd ref="{junction_id}"/><nd ref="{3000 + index}"/>'
                    f'<tag k="highway" v="residential"/>'
                    f'<tag k="name" v="Test Street {index:02d}"/></way>'
                ),
                (
                    f'<way id="{7000 + index}"><nd ref="{4000 + index}"/>'
                    f'<nd ref="{junction_id}"/><nd ref="{5000 + index}"/>'
                    f'<tag k="highway" v="residential"/>'
                    f'<tag k="name" v="Cross Street {index:02d}"/></way>'
                ),
            ]
        )

    elements.extend(
        [
            '<node id="99999" lon="NaN" lat="6.489"/>',
            (
                '<way id="99998"><nd ref="99999"/><nd ref="2000"/>'
                '<tag k="highway" v="residential"/><tag k="name" v="Invalid Street"/></way>'
            ),
            (
                '<way id="99997"><nd ref="99999"/><nd ref="3000"/>'
                '<tag k="highway" v="residential"/>'
                '<tag k="name" v="Invalid Cross Street"/></way>'
            ),
        ]
    )
    _, longitude, latitude = junctions[0]
    canal_nodes = [
        ("9001", longitude, latitude - 0.0003),
        ("9002", longitude, latitude + 0.0003),
    ]
    for node_id, lon, lat in canal_nodes:
        elements.append(f'<node id="{node_id}" lon="{lon}" lat="{lat}"/>')
    elements.append(
        '<way id="9000"><nd ref="9001"/><nd ref="9002"/>'
        '<tag k="waterway" v="canal"/><tag k="name" v="Test Canal"/></way>'
    )
    elements.append("</osm>")
    return "".join(elements).encode("utf-8")


def test_fetch_drains_writes_osm_candidate_inventory(tmp_path, monkeypatch) -> None:
    aoi_path = tmp_path / "aoi.geojson"
    dem_path = tmp_path / "dem.tif"
    out_dir = tmp_path / "processed"
    _write_aoi(aoi_path)
    _write_dem(dem_path)
    requests = []

    def fake_urlopen(request, timeout):
        requests.append((request.full_url, timeout, request.headers["User-agent"]))
        return io.BytesIO(_osm_fixture())

    monkeypatch.setattr(drains, "urlopen", fake_urlopen)

    output = drains.fetch_drains(aoi_path, dem_path, out_dir)
    collection = json.loads(output.read_text(encoding="utf-8"))

    assert len(requests) == 1
    assert requests[0][0].startswith(drains.OSM_MAP_URL)
    assert "bbox=" in requests[0][0]
    assert requests[0][1] == 90
    assert requests[0][2].startswith("DrainWatch-Ai/")
    assert collection["attribution"] == drains.OSM_ATTRIBUTION
    assert collection["candidate_count"] >= 30
    assert len(collection["features"]) == collection["candidate_count"]
    assert all(
        feature["properties"]["source"] == drains.OSM_SOURCE
        and feature["properties"]["verification_status"] == drains.VERIFICATION_STATUS
        and feature["properties"]["mock"] is False
        for feature in collection["features"]
    )
    first = next(
        feature
        for feature in collection["features"]
        if feature["properties"]["osm_node_id"] == "1000"
    )
    assert first["geometry"]["coordinates"] == pytest.approx([3.347, 6.489])
    assert "Test Canal" in first["properties"]["crossing_waterways"]


def test_fetch_drains_fails_if_osm_has_too_few_candidates(tmp_path, monkeypatch) -> None:
    aoi_path = tmp_path / "aoi.geojson"
    dem_path = tmp_path / "dem.tif"
    _write_aoi(aoi_path)
    _write_dem(dem_path)
    monkeypatch.setattr(drains, "urlopen", lambda *_args, **_kwargs: io.BytesIO(_osm_fixture(2)))

    with pytest.raises(ValueError, match="only 2 distinct"):
        drains.fetch_drains(aoi_path, dem_path, tmp_path / "processed")
