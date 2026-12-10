"""Tests for D8 flow routing helpers and QA rendering."""

import io
import json
from pathlib import Path

import numpy as np
import pytest

from drainwatch_geo import qa, waterways
from drainwatch_geo.flow import _accumulate_d8


def test_accumulate_d8_counts_upstream_cells() -> None:
    flow_direction = np.array([[1, 1, -1]], dtype=np.int16)
    valid = np.ones(flow_direction.shape, dtype=bool)

    accumulation, downstream, upstream = _accumulate_d8(flow_direction, valid)

    assert accumulation.tolist() == [[1, 2, 3]]
    assert downstream.tolist() == [1, 2, -1]
    assert upstream == [[], [0], [1]]


def test_accumulate_d8_rejects_cycles() -> None:
    flow_direction = np.array([[1, 16]], dtype=np.int16)
    valid = np.ones(flow_direction.shape, dtype=bool)

    with pytest.raises(RuntimeError, match="contains a cycle"):
        _accumulate_d8(flow_direction, valid)


def test_proxy_score_combines_distance_and_relative_elevation() -> None:
    assert waterways._proxy_score(125, 1, 250, 2) == pytest.approx(0.25)
    assert waterways._proxy_score(125, -1, 250, 2) == pytest.approx(0.5)
    assert waterways._proxy_score(250, 0, 250, 2) == 0


def test_fetch_osm_waterways_clips_and_labels_channel_source(tmp_path, monkeypatch) -> None:
    aoi_path = tmp_path / "aoi.geojson"
    output_path = tmp_path / "waterways.geojson"
    aoi = {
        "type": "Polygon",
        "coordinates": [
            [
                [3.3461, 6.4858],
                [3.3636, 6.4858],
                [3.3636, 6.4926],
                [3.3461, 6.4926],
                [3.3461, 6.4858],
            ]
        ],
    }
    _write_geojson(aoi_path, aoi)
    osm_xml = b"""<osm>
      <node id="1" lon="3.3450" lat="6.4890"/>
      <node id="2" lon="3.3500" lat="6.4890"/>
      <way id="42">
        <nd ref="1"/><nd ref="2"/>
        <tag k="waterway" v="canal"/><tag k="name" v="Sample Canal"/>
      </way>
      <way id="43">
        <nd ref="1"/><nd ref="2"/>
        <tag k="highway" v="residential"/>
      </way>
    </osm>"""
    requests = []

    def fake_urlopen(request, timeout):
        requests.append((request.full_url, timeout))
        return io.BytesIO(osm_xml)

    monkeypatch.setattr(waterways, "urlopen", fake_urlopen)

    result = waterways.fetch_osm_waterways(aoi_path, output_path)
    document = json.loads(result.read_text(encoding="utf-8"))

    assert requests[0][0].startswith(waterways.OSM_MAP_URL)
    assert requests[0][1] == 90
    assert len(document["features"]) == 1
    feature = document["features"][0]
    assert feature["properties"]["id"] == "OSM-WAY-42-1"
    assert feature["properties"]["name"] == "Sample Canal"
    assert feature["properties"]["mock"] is False
    assert min(point[0] for point in feature["geometry"]["coordinates"]) == pytest.approx(3.3461)


def _write_geojson(path: Path, document: dict) -> None:
    path.write_text(json.dumps(document), encoding="utf-8")


def test_render_flow_qa_uses_imagery_and_writes_attributed_png(tmp_path, monkeypatch) -> None:
    image = pytest.importorskip("PIL.Image")
    aoi_path = tmp_path / "aoi.geojson"
    catchments_path = tmp_path / "catchments.geojson"
    streams_path = tmp_path / "streams.geojson"
    buildings_path = tmp_path / "buildings.geojson"
    output_path = tmp_path / "flow_qa.png"
    polygon = {
        "type": "Polygon",
        "coordinates": [
            [
                [3.35, 6.49],
                [3.351, 6.49],
                [3.351, 6.491],
                [3.35, 6.491],
                [3.35, 6.49],
            ]
        ],
    }
    _write_geojson(aoi_path, polygon)
    _write_geojson(
        catchments_path,
        {
            "type": "FeatureCollection",
            "features": [{"type": "Feature", "properties": {}, "geometry": polygon}],
        },
    )
    _write_geojson(
        streams_path,
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {},
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [[3.35, 6.49], [3.351, 6.491]],
                    },
                }
            ],
        },
    )
    _write_geojson(buildings_path, {"type": "FeatureCollection", "features": []})
    tile_bytes = io.BytesIO()
    image.new("RGB", (256, 256), (40, 80, 120)).save(tile_bytes, format="PNG")

    requests = []

    def fake_urlopen(request, timeout):
        requests.append((request.full_url, timeout))
        return io.BytesIO(tile_bytes.getvalue())

    monkeypatch.setattr(qa, "urlopen", fake_urlopen)

    result = qa.render_flow_qa(
        aoi_path,
        catchments_path,
        streams_path,
        buildings_path,
        output_path,
        threshold=100,
    )

    assert result == output_path
    assert output_path.is_file()
    assert 1 <= len(requests) <= 64
    assert all(url.startswith(qa.ESRI_IMAGERY_URL) for url, _ in requests)
    assert all(timeout == 60 for _, timeout in requests)
    with image.open(output_path) as rendered:
        assert rendered.width > 0
        assert rendered.height > 54
