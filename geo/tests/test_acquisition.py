"""Tests for downloading and clipping public AOI source data."""

import gzip
import io
import json
from pathlib import Path

import pytest

from drainwatch_geo import buildings, dem

AOI_BOUNDS = (3.3461, 6.4858, 3.3636, 6.4926)


def _write_aoi(path: Path) -> None:
    min_lon, min_lat, max_lon, max_lat = AOI_BOUNDS
    feature = {
        "type": "Feature",
        "properties": {},
        "geometry": {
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
        },
    }
    path.write_text(
        json.dumps({"type": "FeatureCollection", "features": [feature]}),
        encoding="utf-8",
    )


def _terrain_tile_bytes(x: int, y: int) -> bytes:
    np = pytest.importorskip("numpy")
    pytest.importorskip("rasterio")
    from rasterio.io import MemoryFile
    from rasterio.transform import from_origin

    zoom = 12
    world_extent = 20037508.342789244
    tile_width = world_extent * 2 / (1 << zoom)
    left = -world_extent + x * tile_width
    top = world_extent - y * tile_width
    with MemoryFile() as memory_file:
        with memory_file.open(
            driver="GTiff",
            width=512,
            height=512,
            count=1,
            dtype="int16",
            crs="EPSG:3857",
            transform=from_origin(left, top, tile_width / 512, tile_width / 512),
            nodata=-32768,
        ) as dataset:
            dataset.write(np.full((1, 512, 512), 8, dtype="int16"))
        return memory_file.read()


def test_fetch_dem_downloads_clips_and_reprojects(tmp_path, monkeypatch) -> None:
    rasterio = pytest.importorskip("rasterio")
    aoi_path = tmp_path / "aoi.geojson"
    out_dir = tmp_path / "processed"
    _write_aoi(aoi_path)
    urls = []

    def fake_urlopen(request, timeout):
        assert timeout == 60
        urls.append(request.full_url)
        _, x, y_name = request.full_url.rsplit("/", 2)
        x = int(x)
        y = int(y_name.removesuffix(".tif"))
        return io.BytesIO(_terrain_tile_bytes(x, y))

    monkeypatch.setattr(dem, "urlopen", fake_urlopen)

    output = dem.fetch_dem(aoi_path, dem.TERRAIN_SOURCE, out_dir)

    assert output.exists()
    assert len(urls) == 2
    assert {url.rsplit("/", 1)[-1].removesuffix(".tif") for url in urls} == {"1973", "1974"}
    assert all("/12/2086/" in url for url in urls)
    with rasterio.open(output) as dataset:
        assert dataset.crs.to_string() == "EPSG:32631"
        assert dataset.width > 0
        assert dataset.height > 0
        assert dataset.read(1).max() == 8
        assert dataset.tags()["source"] == "Mapzen Terrain Tiles"


def _gzip_features(features: list[dict]) -> bytes:
    payload = io.BytesIO()
    with gzip.GzipFile(fileobj=payload, mode="wb") as stream:
        for feature in features:
            stream.write(json.dumps(feature).encode("utf-8") + b"\n")
    return payload.getvalue()


def _building_feature(min_lon, min_lat, max_lon, max_lat) -> dict:
    return {
        "type": "Feature",
        "properties": {"confidence": 0.9, "height": None},
        "geometry": {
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
        },
    }


def test_fetch_buildings_downloads_matching_shard_and_clips(tmp_path, monkeypatch) -> None:
    shapely = pytest.importorskip("shapely.geometry")
    aoi_path = tmp_path / "aoi.geojson"
    out_dir = tmp_path / "processed"
    _write_aoi(aoi_path)
    shard_url = "https://data.example.test/nigeria.csv.gz"
    index = (
        "Location,QuadKey,Url,Size,UploadDate\n"
        f"Nigeria,122220320,{shard_url},1KB,2026-11-12\n"
        "Nigeria,122220321,https://data.example.test/outside.csv.gz,1KB,2026-11-12\n"
    ).encode()
    shard = _gzip_features(
        [
            _building_feature(3.35, 6.489, 3.351, 6.49),
            _building_feature(3.363, 6.489, 3.365, 6.49),
            _building_feature(3.30, 6.489, 3.31, 6.49),
        ]
    )
    requested_urls = []

    def fake_urlopen(request, timeout):
        assert timeout in {60, 120}
        requested_urls.append(request.full_url)
        return io.BytesIO(index if request.full_url == buildings.BUILDING_INDEX_URL else shard)

    monkeypatch.setattr(buildings, "urlopen", fake_urlopen)

    output = buildings.fetch_buildings(aoi_path, out_dir)
    result = json.loads(output.read_text(encoding="utf-8"))

    assert requested_urls == [buildings.BUILDING_INDEX_URL, shard_url]
    assert len(result["features"]) == 2
    assert result["features"][0]["properties"]["source"] == buildings.BUILDING_SOURCE
    assert result["features"][0]["properties"]["confidence"] == 0.9
    assert shapely.shape(result["features"][1]["geometry"]).bounds[2] == pytest.approx(3.3636)
    assert all(feature["properties"]["mock"] is False for feature in result["features"])


def test_fetch_buildings_reports_when_index_has_no_aoi_tile(tmp_path, monkeypatch) -> None:
    aoi_path = tmp_path / "aoi.geojson"
    _write_aoi(aoi_path)
    index = (
        b"Location,QuadKey,Url,Size,UploadDate\n"
        b"Nigeria,122220321,https://data.example.test/outside.csv.gz,1KB,2026-11-12\n"
    )

    def fake_urlopen(request, timeout):
        assert request.full_url == buildings.BUILDING_INDEX_URL
        assert timeout == 60
        return io.BytesIO(index)

    monkeypatch.setattr(buildings, "urlopen", fake_urlopen)

    with pytest.raises(FileNotFoundError, match="No Nigeria building-footprint tile"):
        buildings.fetch_buildings(aoi_path, tmp_path / "processed")
