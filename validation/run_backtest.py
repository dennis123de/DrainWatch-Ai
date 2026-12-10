"""Create a cautious spatial coverage diagnostic for the documented Lagos flood."""

from __future__ import annotations

import argparse
import json
import math
from html import escape
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import Point
from shapely.ops import nearest_points, transform

ROOT = Path(__file__).resolve().parents[1]
AOI_PATH = ROOT / "geo" / "aoi" / "aoi.geojson"
ZONES_PATH = ROOT / "data" / "processed" / "zones.geojson"
EVENT_PATH = ROOT / "validation" / "event_evidence.json"
FIGURE_PATH = ROOT / "validation" / "backtest_figure.svg"
RESULTS_PATH = ROOT / "validation" / "backtest_results.json"
TOP_K = 1


def _read_collection(path: Path, label: str) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"{label} not found: {path}")
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict) or document.get("type") != "FeatureCollection":
        raise ValueError(f"{label} must be a GeoJSON FeatureCollection: {path}")
    features = document.get("features")
    if not isinstance(features, list):
        raise TypeError(f"{label} FeatureCollection has no feature list: {path}")
    return features


def _polygon_parts(geometry):
    if geometry.geom_type == "Polygon":
        yield geometry
    elif geometry.geom_type == "MultiPolygon":
        yield from geometry.geoms
    elif geometry.geom_type == "GeometryCollection":
        for part in geometry.geoms:
            yield from _polygon_parts(part)


def _coverage_rate(points: list[Point], zones: list) -> float | None:
    if not points:
        return None
    hits = sum(any(zone.intersects(point) for zone in zones) for point in points)
    return hits / len(points)


def _random_zone_rate(points: list[Point], zones: list) -> float | None:
    if not points:
        return None
    if not zones:
        raise ValueError("Random-zone baseline requires at least one zone")
    return sum(
        sum(zone.intersects(point) for zone in zones) / len(zones) for point in points
    ) / len(points)


def _svg_text(x: float, y: float, text: str, **attributes: str) -> str:
    rendered = " ".join(
        f'{key.replace("_", "-")}="{escape(value)}"' for key, value in attributes.items()
    )
    return f'<text x="{x:.1f}" y="{y:.1f}" {rendered}>{escape(text)}</text>'


def _render_figure(
    zones: list[dict],
    projected_zones: list,
    projected_event,
    projected_aoi,
    top_zone: dict,
    result: dict,
    output_path: Path,
) -> None:
    width, height = 1200, 760
    map_x, map_y, map_width, map_height = 54.0, 108.0, 655.0, 560.0
    bounds = [projected_aoi.bounds, projected_event.bounds]
    bounds.extend(zone.bounds for zone in projected_zones)
    min_x = min(bound[0] for bound in bounds)
    min_y = min(bound[1] for bound in bounds)
    max_x = max(bound[2] for bound in bounds)
    max_y = max(bound[3] for bound in bounds)
    padding_x = (max_x - min_x) * 0.06
    padding_y = (max_y - min_y) * 0.08
    min_x -= padding_x
    max_x += padding_x
    min_y -= padding_y
    max_y += padding_y
    scale = min(map_width / (max_x - min_x), map_height / (max_y - min_y))

    def screen(point) -> tuple[float, float]:
        return (
            map_x + (point[0] - min_x) * scale,
            map_y + map_height - (point[1] - min_y) * scale,
        )

    def path_for(geometry) -> str:
        paths = []
        for polygon in _polygon_parts(geometry):
            coordinates = list(polygon.exterior.coords)
            if not coordinates:
                continue
            x, y = screen(coordinates[0])
            path = [f"M{x:.1f},{y:.1f}"]
            for coordinate in coordinates[1:]:
                x, y = screen(coordinate)
                path.append(f"L{x:.1f},{y:.1f}")
            path.append("Z")
            paths.append(" ".join(path))
        return " ".join(paths)

    projected_aoi_shape = projected_aoi
    top_zone_id = top_zone["properties"]["id"]
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f6f8f6"/>',
        '<text x="54" y="52" fill="#0f172a" font-family="Arial, sans-serif" font-size="30" font-weight="700">Flood-event coverage: not estimable</text>',
        '<text x="55" y="82" fill="#526170" font-family="Arial, sans-serif" font-size="16">28 June 2026 report · provisional Bode Thomas AOI · no validated in-AOI event point</text>',
        f'<rect x="{map_x:.0f}" y="{map_y:.0f}" width="{map_width:.0f}" height="{map_height:.0f}" rx="14" fill="#ffffff" stroke="#dce5e2"/>',
    ]

    for zone_feature, zone_geometry in zip(zones, projected_zones, strict=True):
        properties = zone_feature["properties"]
        zone_id = str(properties["id"])
        is_top = zone_id == top_zone_id
        fill = "#0f766e" if is_top else "#b8d7ce"
        stroke = "#064e49" if is_top else "#6c9e92"
        svg.append(
            f'<path d="{path_for(zone_geometry)}" fill="{fill}" fill-opacity="{0.8 if is_top else 0.45}" stroke="{stroke}" stroke-width="{3 if is_top else 1.5}"/>'
        )
        label_x, label_y = screen(zone_geometry.representative_point().coords[0])
        svg.append(f'<circle cx="{label_x:.1f}" cy="{label_y:.1f}" r="5" fill="{stroke}"/>')
        svg.append(
            _svg_text(
                label_x + 8,
                label_y - 8,
                f"{zone_id} · risk {float(properties['risk']):.1f}",
                fill="#0f172a",
                font_family="Arial, sans-serif",
                font_size="13",
                font_weight="700",
            )
        )

    svg.append(
        f'<path d="{path_for(projected_aoi_shape)}" fill="none" stroke="#0f172a" stroke-width="2.5" stroke-dasharray="8 5"/>'
    )
    nearest_aoi_point, nearest_event_point = nearest_points(projected_aoi, projected_event)
    line_start = screen(nearest_aoi_point.coords[0])
    line_end = screen(nearest_event_point.coords[0])
    svg.append(
        f'<line x1="{line_start[0]:.1f}" y1="{line_start[1]:.1f}" x2="{line_end[0]:.1f}" y2="{line_end[1]:.1f}" stroke="#8a4b00" stroke-width="2" stroke-dasharray="6 5"/>'
    )
    event_x, event_y = screen(projected_event.coords[0])
    svg.append(
        f'<path d="M{event_x:.1f},{event_y - 10:.1f} L{event_x + 10:.1f},{event_y:.1f} L{event_x:.1f},{event_y + 10:.1f} L{event_x - 10:.1f},{event_y:.1f} Z" fill="#f2b84b" stroke="#704600" stroke-width="2"/>'
    )
    svg.append(
        _svg_text(
            event_x + 14,
            event_y + 4,
            "Fashoro Street · approximate, excluded",
            fill="#704600",
            font_family="Arial, sans-serif",
            font_size="14",
            font_weight="700",
        )
    )

    diagnostic = result["outside_aoi_diagnostic"]
    valid_count = result["eligible_event_locations"]
    random_text = (
        "N/A — no eligible event locations"
        if valid_count == 0
        else f"{100 * result['random_baseline_expected_overlap_rate']:.1f}% expected"
    )
    top_text = (
        "N/A — no eligible event locations"
        if valid_count == 0
        else f"{100 * result['top_k_overlap_rate']:.1f}%"
    )
    panel_x = 752
    svg.extend(
        [
            f'<rect x="{panel_x}" y="108" width="394" height="560" rx="14" fill="#ffffff" stroke="#dce5e2"/>',
            _svg_text(
                panel_x + 24,
                150,
                "EXPLORATORY COMPARISON",
                fill="#0f766e",
                font_family="Arial, sans-serif",
                font_size="13",
                font_weight="700",
                letter_spacing="1.5",
            ),
            _svg_text(
                panel_x + 24,
                187,
                f"Top-1 zone: {top_zone_id}",
                fill="#0f172a",
                font_family="Arial, sans-serif",
                font_size="21",
                font_weight="700",
            ),
            _svg_text(
                panel_x + 24,
                218,
                f"Static exported risk: {float(top_zone['properties']['risk']):.1f}",
                fill="#526170",
                font_family="Arial, sans-serif",
                font_size="15",
            ),
            _svg_text(
                panel_x + 24,
                278,
                "Eligible in-AOI event locations",
                fill="#526170",
                font_family="Arial, sans-serif",
                font_size="15",
            ),
            _svg_text(
                panel_x + 24,
                310,
                str(valid_count),
                fill="#0f172a",
                font_family="Arial, sans-serif",
                font_size="28",
                font_weight="700",
            ),
            _svg_text(
                panel_x + 24,
                362,
                f"Top-1 overlap: {top_text}",
                fill="#0f172a",
                font_family="Arial, sans-serif",
                font_size="15",
                font_weight="700",
            ),
            _svg_text(
                panel_x + 24,
                391,
                f"Random-zone baseline: {random_text}",
                fill="#0f172a",
                font_family="Arial, sans-serif",
                font_size="15",
                font_weight="700",
            ),
            '<line x1="776" y1="420" x2="1122" y2="420" stroke="#dce5e2"/>',
            _svg_text(
                panel_x + 24,
                455,
                "OUTSIDE-AOI DIAGNOSTIC ONLY",
                fill="#8a4b00",
                font_family="Arial, sans-serif",
                font_size="13",
                font_weight="700",
                letter_spacing="1.1",
            ),
            _svg_text(
                panel_x + 24,
                487,
                f"Top-1: {diagnostic['top_k_hits']}/1",
                fill="#0f172a",
                font_family="Arial, sans-serif",
                font_size="16",
                font_weight="700",
            ),
            _svg_text(
                panel_x + 24,
                516,
                f"Random zone: {diagnostic['random_zone_expected_hits']:.2f}/1",
                fill="#0f172a",
                font_family="Arial, sans-serif",
                font_size="16",
                font_weight="700",
            ),
            _svg_text(
                panel_x + 24,
                551,
                f"Approx. distance to AOI: {result['outside_aoi_diagnostic']['distance_to_aoi_m']:.0f} m",
                fill="#526170",
                font_family="Arial, sans-serif",
                font_size="14",
            ),
            _svg_text(
                panel_x + 24,
                590,
                "Equal zero is forced by the spatial mismatch;",
                fill="#526170",
                font_family="Arial, sans-serif",
                font_size="13",
            ),
            _svg_text(
                panel_x + 24,
                610,
                "it is not evidence for or against the ranking.",
                fill="#526170",
                font_family="Arial, sans-serif",
                font_size="13",
            ),
            '<text x="54" y="708" fill="#526170" font-family="Arial, sans-serif" font-size="12">Zone geometry/risk: provisional DrainWatch exports. Approximate Fashoro geocode is unverified and conflicts with the report’s Surulere label. © OpenStreetMap contributors.</text>',
            "</svg>",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(svg) + "\n", encoding="utf-8")


def run(
    aoi_path: Path,
    zones_path: Path,
    event_path: Path,
    figure_path: Path,
    results_path: Path = RESULTS_PATH,
) -> dict:
    try:
        from shapely.geometry import shape
    except ImportError as exc:
        raise RuntimeError(
            "Backtest map generation requires the geo spatial extra; install with "
            '`python -m pip install -e "./geo[spatial]"`.'
        ) from exc

    aoi_features = _read_collection(aoi_path, "AOI")
    zone_features = _read_collection(zones_path, "Zones")
    event_document = json.loads(event_path.read_text(encoding="utf-8"))
    if not aoi_features or not zone_features or not event_document.get("locations"):
        raise ValueError("AOI, zones, and event evidence must each contain features")
    if len(zone_features) < TOP_K:
        raise ValueError(f"Top-K={TOP_K} requires at least {TOP_K} zones")

    aoi = shape(aoi_features[0]["geometry"])
    zones = []
    for feature in zone_features:
        properties = feature.get("properties") or {}
        risk = properties.get("risk")
        zone_id = properties.get("id")
        if (
            not zone_id
            or not isinstance(risk, (int, float))
            or not math.isfinite(risk)
            or not 0 <= risk <= 100
        ):
            raise ValueError("Every zone needs an id and finite [0,100] risk value")
        zones.append((feature, shape(feature["geometry"])))
    zones.sort(
        key=lambda item: (-float(item[0]["properties"]["risk"]), str(item[0]["properties"]["id"]))
    )
    top_features = [feature for feature, _ in zones[:TOP_K]]
    top_geometries = [geometry for _, geometry in zones[:TOP_K]]

    locations = []
    for location in event_document["locations"]:
        longitude, latitude = location["coordinates_lon_lat"]
        point = Point(longitude, latitude)
        if location.get("verification_status") == "verified_in_aoi" and aoi.covers(point):
            locations.append((location, point))
    eligible_points = [point for _, point in locations]

    outside_location = next(
        (
            location
            for location in event_document["locations"]
            if location.get("verification_status") != "verified_in_aoi"
        ),
        None,
    )
    if outside_location is None:
        raise ValueError("This diagnostic expects an explicitly unverified event location")
    outside_point = Point(outside_location["coordinates_lon_lat"])
    if aoi.covers(outside_point):
        raise ValueError("Unverified diagnostic point is unexpectedly inside the AOI")

    project = Transformer.from_crs("EPSG:4326", "EPSG:32631", always_xy=True).transform
    projected_aoi = transform(project, aoi)
    projected_zones = [transform(project, geometry) for _, geometry in zones]
    projected_event = transform(project, outside_point)
    distance_to_aoi_m = float(projected_aoi.distance(projected_event))
    zone_geometries = [geometry for _, geometry in zones]
    outside_top_hits = sum(geometry.intersects(outside_point) for geometry in top_geometries)
    outside_random_rate = _random_zone_rate([outside_point], zone_geometries)

    results = {
        "event_date": event_document["event_date"],
        "method": {
            "top_k": TOP_K,
            "ranking": "zones.geojson properties.risk descending; zone id ascending tie-break",
            "metric": "fraction of verified in-AOI event points intersecting the top-K zones",
            "random_baseline": "exact expected fraction for a uniform random K-zone subset",
            "retrospective_note": "Zone risks were generated and inspected for GEO-05 before this method was written.",
        },
        "zone_count": len(zones),
        "top_zones": [
            {
                "id": feature["properties"]["id"],
                "risk": float(feature["properties"]["risk"]),
            }
            for feature in top_features
        ],
        "eligible_event_locations": len(eligible_points),
        "top_k_overlap_rate": _coverage_rate(eligible_points, top_geometries),
        "random_baseline_expected_overlap_rate": _random_zone_rate(
            eligible_points, zone_geometries
        ),
        "status": "not_estimable" if not eligible_points else "exploratory",
        "outside_aoi_diagnostic": {
            "location_id": outside_location["id"],
            "verification_status": outside_location["verification_status"],
            "inside_aoi": False,
            "distance_to_aoi_m": round(distance_to_aoi_m, 1),
            "top_k_hits": int(outside_top_hits),
            "random_zone_expected_hits": round(float(outside_random_rate), 4),
            "random_zone_count": len(zone_geometries),
            "interpretation": "Excluded from backtest; zero overlap is forced by the AOI mismatch.",
        },
        "limitations": [
            "No source-backed, geocoded affected location is verified inside the AOI.",
            "The Fashoro Street coordinate is an approximate OSM geocode with a location-name discrepancy.",
            "The exported zone risk is a static criticality heuristic, not a flood prediction.",
            "The outside-AOI diagnostic is not evidence for or against model ranking.",
        ],
    }

    results_path.write_text(
        json.dumps(results, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    _render_figure(
        [feature for feature, _ in zones],
        projected_zones,
        projected_event,
        projected_aoi,
        top_features[0],
        results,
        figure_path,
    )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aoi", type=Path, default=AOI_PATH)
    parser.add_argument("--zones", type=Path, default=ZONES_PATH)
    parser.add_argument("--events", type=Path, default=EVENT_PATH)
    parser.add_argument("--figure", type=Path, default=FIGURE_PATH)
    parser.add_argument("--results", type=Path, default=RESULTS_PATH)
    args = parser.parse_args()
    result = run(args.aoi, args.zones, args.events, args.figure, args.results)
    print(
        f"Backtest status: {result['status']}; "
        f"eligible in-AOI event locations: {result['eligible_event_locations']}; "
        f"wrote {args.figure} and {args.results}"
    )


if __name__ == "__main__":
    main()
