"""Extract provisional road-junction drainage candidates from OpenStreetMap."""

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OSM_MAP_URL = "https://api.openstreetmap.org/api/0.6/map"
OSM_ATTRIBUTION = "© OpenStreetMap contributors"
OSM_SOURCE = "osm_waterway_and_road_junctions"
VERIFICATION_STATUS = "provisional_osm_derived"
WATERWAY_TYPES = {"canal", "ditch", "drain", "river", "stream"}
EXCLUDED_HIGHWAY_TYPES = {
    "bridleway",
    "construction",
    "cycleway",
    "footway",
    "path",
    "pedestrian",
    "platform",
    "proposed",
    "steps",
}
MINIMUM_CANDIDATES = 30
JUNCTION_DEDUPLICATION_METRES = 15.0
CROSSING_NODE_SNAP_METRES = 20.0


def _read_osm_document(aoi_path: Path):
    from drainwatch_geo.aoi import load_aoi_geometry

    aoi = load_aoi_geometry(aoi_path)
    min_lon, min_lat, max_lon, max_lat = aoi.bounds
    query = urlencode({"bbox": f"{min_lon},{min_lat},{max_lon},{max_lat}"})
    request = Request(
        f"{OSM_MAP_URL}?{query}",
        headers={"User-Agent": "DrainWatch-Ai/1.0 (github.com/dennis123de/DrainWatch-Ai)"},
    )
    try:
        with urlopen(request, timeout=90) as response:
            document = ET.fromstring(response.read())
    except URLError as exc:
        raise RuntimeError(f"Unable to download OSM data for the AOI: {exc}") from exc
    except ET.ParseError as exc:
        raise ValueError("OSM map response was not valid XML") from exc
    return aoi, document


def _parse_document(document: ET.Element):
    nodes = {}
    for node in document.findall("./node"):
        longitude = float(node.attrib["lon"])
        latitude = float(node.attrib["lat"])
        if (
            not math.isfinite(longitude)
            or not math.isfinite(latitude)
            or not -180 <= longitude <= 180
            or not -90 <= latitude <= 90
        ):
            continue
        nodes[node.attrib["id"]] = (
            longitude,
            latitude,
            {tag.attrib["k"]: tag.attrib["v"] for tag in node.findall("./tag")},
        )
    ways = []
    memberships: dict[str, list[tuple[str, dict[str, str]]]] = {}
    for element in document.findall("./way"):
        tags = {tag.attrib["k"]: tag.attrib["v"] for tag in element.findall("./tag")}
        node_ids = [node.attrib["ref"] for node in element.findall("./nd")]
        way_id = element.attrib["id"]
        ways.append((way_id, tags, node_ids))
        for node_id in node_ids:
            memberships.setdefault(node_id, []).append((way_id, tags))
    return nodes, ways, memberships


def _named_roads(ways):
    return [
        (way_id, tags, node_ids)
        for way_id, tags, node_ids in ways
        if tags.get("highway") not in EXCLUDED_HIGHWAY_TYPES
        and tags.get("highway")
        and (tags.get("name") or tags.get("ref"))
    ]


def _waterway_geometries(ways, nodes, aoi, project):
    from shapely.geometry import LineString
    from shapely.ops import transform as transform_geometry

    result = []
    for way_id, tags, node_ids in ways:
        name = tags.get("name")
        if tags.get("waterway") not in WATERWAY_TYPES or not name:
            continue
        if any(node_id not in nodes for node_id in node_ids):
            continue
        coordinates = [(nodes[node_id][0], nodes[node_id][1]) for node_id in node_ids]
        if len(coordinates) < 2:
            continue
        clipped = LineString(coordinates).intersection(aoi)
        if clipped.is_empty:
            continue
        result.append((way_id, name, tags["waterway"], transform_geometry(project, clipped)))
    return result


def _point_parts(geometry):
    if geometry.geom_type == "Point":
        yield geometry
    elif geometry.geom_type in {"MultiPoint", "GeometryCollection"}:
        for part in geometry.geoms:
            yield from _point_parts(part)


def _feature(
    node_id: str,
    coordinate: tuple[float, float],
    name: str,
    candidate_type: str,
    street_names: list[str],
    way_ids: set[str],
    elevation_m: float,
    nearest_waterway: tuple[str, str, float] | None,
    crossing_waterways: list[str] | None = None,
) -> dict:
    properties = {
        "id": f"DRN-OSM-{node_id}",
        "name": name,
        "severity": None,
        "blockage_type": "none",
        "confidence": 0.0,
        "homes_exposed": 0,
        "criticality": 0.0,
        "catchment_id": None,
        "status": "unverified",
        "last_report_at": None,
        "mock": False,
        "source": OSM_SOURCE,
        "verification_status": VERIFICATION_STATUS,
        "candidate_type": candidate_type,
        "osm_node_id": node_id,
        "osm_url": f"https://www.openstreetmap.org/node/{node_id}",
        "osm_way_ids": sorted(way_ids),
        "street_names": street_names,
        "dem_elevation_m_estimate": round(elevation_m, 2),
    }
    if nearest_waterway is not None:
        properties["nearest_waterway"] = nearest_waterway[0]
        properties["waterway_distance_m_estimate"] = round(nearest_waterway[2], 2)
    if crossing_waterways:
        properties["crossing_waterways"] = sorted(set(crossing_waterways))
    return {
        "type": "Feature",
        "properties": properties,
        "geometry": {"type": "Point", "coordinates": [coordinate[0], coordinate[1]]},
    }


def _extract_candidates(document: ET.Element, aoi, dem_path: Path) -> list[dict]:
    import numpy as np
    import rasterio
    from pyproj import Transformer
    from shapely.geometry import LineString, Point
    from shapely.ops import transform as transform_geometry

    nodes, ways, memberships = _parse_document(document)
    with rasterio.open(dem_path) as dem:
        if dem.crs is None or not dem.crs.is_projected:
            raise ValueError(f"DEM must have a projected CRS: {dem_path}")
        if dem.crs.linear_units.lower() not in {"metre", "meter"}:
            raise ValueError(f"DEM must use metre units: {dem_path}")
        project = Transformer.from_crs("EPSG:4326", dem.crs, always_xy=True).transform
        waterways = _waterway_geometries(ways, nodes, aoi, project)
        roads = _named_roads(ways)

        def elevation_at(coordinate: tuple[float, float]) -> float | None:
            projected = transform_geometry(project, Point(coordinate))
            value = next(iter(dem.sample([(projected.x, projected.y)], masked=True)))[0]
            if np.ma.is_masked(value) or not np.isfinite(value):
                return None
            return float(value)

        def nearest_waterway(point):
            if not waterways:
                return None
            closest = min(
                waterways,
                key=lambda item: transform_geometry(project, point).distance(item[3]),
            )
            distance = transform_geometry(project, point).distance(closest[3])
            return closest[1], closest[2], float(distance)

        features_by_node: dict[str, dict] = {}
        candidate_points = []
        for node_id, (longitude, latitude, _) in nodes.items():
            coordinate = (longitude, latitude)
            point = Point(coordinate)
            if not aoi.covers(point):
                continue
            attached = [
                (way_id, tags)
                for way_id, tags in memberships.get(node_id, [])
                if tags.get("highway") not in EXCLUDED_HIGHWAY_TYPES
                and tags.get("highway")
                and (tags.get("name") or tags.get("ref"))
            ]
            names = sorted({tags.get("name") or tags.get("ref") for _, tags in attached})
            if len(names) < 2:
                continue
            elevation = elevation_at(coordinate)
            if elevation is None:
                continue
            projected_point = transform_geometry(project, point)
            waterway = nearest_waterway(point)
            candidate_points.append(
                (
                    elevation,
                    waterway[2] if waterway is not None else float("inf"),
                    node_id,
                    coordinate,
                    names,
                    {way_id for way_id, _ in attached},
                    waterway,
                    projected_point,
                )
            )

        selected = []
        for candidate in sorted(candidate_points, key=lambda item: (item[0], item[1], item[2])):
            if any(
                candidate[7].distance(existing[7]) < JUNCTION_DEDUPLICATION_METRES
                for existing in selected
            ):
                continue
            selected.append(candidate)
            elevation, _, node_id, coordinate, names, way_ids, waterway, _ = candidate
            suffix = f" near {waterway[0]}" if waterway and waterway[2] <= 250 else ""
            features_by_node[node_id] = _feature(
                node_id,
                coordinate,
                f"{' / '.join(names)} junction{suffix} (OSM drainage candidate)",
                "street_junction",
                names,
                way_ids,
                elevation,
                waterway,
            )

        for waterway_id, waterway_name, _, waterway_geometry in waterways:
            for road_id, road_tags, road_node_ids in roads:
                if any(node_id not in nodes for node_id in road_node_ids):
                    continue
                road_coordinates = [
                    (nodes[node_id][0], nodes[node_id][1]) for node_id in road_node_ids
                ]
                if len(road_coordinates) < 2:
                    continue
                road_geometry = transform_geometry(project, LineString(road_coordinates))
                for crossing in _point_parts(road_geometry.intersection(waterway_geometry)):
                    road_nodes = [
                        (
                            transform_geometry(project, Point(nodes[node_id][:2])).distance(
                                crossing
                            ),
                            node_id,
                        )
                        for node_id in road_node_ids
                    ]
                    if not road_nodes:
                        continue
                    snap_distance, node_id = min(road_nodes)
                    if snap_distance > CROSSING_NODE_SNAP_METRES:
                        continue
                    coordinate = nodes[node_id][:2]
                    if not aoi.covers(Point(coordinate)):
                        continue
                    elevation = elevation_at(coordinate)
                    if elevation is None:
                        continue
                    road_name = road_tags.get("name") or road_tags.get("ref")
                    if not road_name:
                        continue
                    existing = features_by_node.get(node_id)
                    crossing_name = (
                        f"{road_name} / {waterway_name} crossing (OSM drainage candidate)"
                    )
                    if existing is None:
                        features_by_node[node_id] = _feature(
                            node_id,
                            coordinate,
                            crossing_name,
                            "road_waterway_crossing",
                            [road_name, waterway_name],
                            {road_id, waterway_id},
                            elevation,
                            nearest_waterway(Point(coordinate)),
                            [waterway_name],
                        )
                    else:
                        props = existing["properties"]
                        props["candidate_type"] = "road_waterway_crossing_and_junction"
                        props["crossing_waterways"] = sorted(
                            set(props.get("crossing_waterways", [])) | {waterway_name}
                        )
                        props["osm_way_ids"] = sorted(
                            set(props["osm_way_ids"]) | {road_id, waterway_id}
                        )
                        props["street_names"] = sorted(set(props["street_names"]) | {road_name})
                        existing["properties"]["name"] = (
                            f"{props['name']} / {waterway_name} crossing"
                        )

        features = list(features_by_node.values())
        features.sort(
            key=lambda feature: (
                feature["properties"]["dem_elevation_m_estimate"],
                feature["properties"].get("waterway_distance_m_estimate", float("inf")),
                feature["properties"]["osm_node_id"],
            )
        )
        return features


def fetch_drains(aoi_path: Path, dem_path: Path, out_dir: Path) -> Path:
    """Fetch OSM road junctions and waterway crossings as provisional drain candidates."""
    if not dem_path.is_file():
        raise FileNotFoundError(f"Clipped DEM not found: {dem_path}")

    aoi, document = _read_osm_document(aoi_path)
    features = _extract_candidates(document, aoi, dem_path)
    if len(features) < MINIMUM_CANDIDATES:
        raise ValueError(
            f"OSM returned only {len(features)} distinct, named, DEM-sampled candidate locations; "
            f"at least {MINIMUM_CANDIDATES} are required. Do not invent or duplicate points."
        )

    output_path = out_dir / "drains.geojson"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    min_lon, min_lat, max_lon, max_lat = aoi.bounds
    osm_base = document.find("./meta")
    output_path.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "name": "Bode Thomas OSM-derived drainage candidates",
                "source": OSM_MAP_URL,
                "attribution": OSM_ATTRIBUTION,
                "generated_at": datetime.now(UTC).isoformat(),
                "osm_base_timestamp": osm_base.attrib.get("osm_base")
                if osm_base is not None
                else None,
                "bbox": [min_lon, min_lat, max_lon, max_lat],
                "candidate_count": len(features),
                "verification_status": VERIFICATION_STATUS,
                "ordering": "DEM elevation ascending, then distance to mapped waterway ascending",
                "features": features,
            },
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(
        f"Wrote {len(features)} provisional OSM drainage candidates to {output_path}; "
        "none are field-verified drains"
    )
    return output_path
