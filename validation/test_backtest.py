import json

from shapely.geometry import box, mapping

from validation.run_backtest import run


def _write_geojson(path, features):
    path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}),
        encoding="utf-8",
    )


def _run_backtest(tmp_path, locations):
    aoi_path = tmp_path / "aoi.geojson"
    zones_path = tmp_path / "zones.geojson"
    event_path = tmp_path / "events.json"
    figure_path = tmp_path / "figure.svg"
    results_path = tmp_path / "results.json"

    _write_geojson(
        aoi_path,
        [{"type": "Feature", "properties": {}, "geometry": mapping(box(3, 6, 3.2, 6.2))}],
    )
    _write_geojson(
        zones_path,
        [
            {
                "type": "Feature",
                "properties": {"id": "CAT-001", "risk": 90},
                "geometry": mapping(box(3.08, 6.04, 3.1, 6.06)),
            },
            {
                "type": "Feature",
                "properties": {"id": "CAT-002", "risk": 50},
                "geometry": mapping(box(3.04, 6.04, 3.06, 6.06)),
            },
        ],
    )
    event_path.write_text(
        json.dumps({"event_date": "2026-06-28", "locations": locations}),
        encoding="utf-8",
    )
    result = run(aoi_path, zones_path, event_path, figure_path, results_path)
    return result, figure_path, results_path


def _outside_event():
    return {
        "id": "outside",
        "coordinates_lon_lat": [3.3, 6.1],
        "verification_status": "approximate_unverified",
    }


def test_no_verified_in_aoi_locations_are_not_estimable(tmp_path):
    result, figure_path, results_path = _run_backtest(tmp_path, [_outside_event()])

    assert result["status"] == "not_estimable"
    assert result["eligible_event_locations"] == 0
    assert result["top_k_overlap_rate"] is None
    assert result["random_baseline_expected_overlap_rate"] is None
    assert json.loads(results_path.read_text(encoding="utf-8")) == result
    assert "not estimable" in figure_path.read_text(encoding="utf-8")


def test_top_zone_overlap_uses_exact_random_zone_baseline(tmp_path):
    verified_location = {
        "id": "verified",
        "coordinates_lon_lat": [3.05, 6.05],
        "verification_status": "verified_in_aoi",
    }
    result, _, _ = _run_backtest(tmp_path, [verified_location, _outside_event()])

    assert result["status"] == "exploratory"
    assert result["top_zones"][0]["id"] == "CAT-001"
    assert result["top_k_overlap_rate"] == 0
    assert result["random_baseline_expected_overlap_rate"] == 0.5
