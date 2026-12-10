"""OSM waterway fallback and estimated building exposure proxy."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from drainwatch_geo.aoi import load_aoi_geometry
from drainwatch_geo.config import GeoConfig
from drainwatch_geo.qa import render_flow_qa

OSM_MAP_URL = "https://api.openstreetmap.org/api/0.6/map"
WATERWAY_TYPES = {"canal", "ditch", "drain", "river", "stream"}
EXPOSURE_METHOD = "OSM waterway proximity and relative elevation (estimate)"


def _line_parts(geometry):
    if geometry.geom_type == "LineString":
        yield geometry
    elif geometry.geom_type in {"MultiLineString", "GeometryCollection"}:
        for part in geometry.geoms:
            yield from _line_parts(part)


def _write_geojson(path: Path, features: list[dict]) -> None:
    path.write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": features},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def fetch_osm_waterways(aoi_path: Path, output_path: Path) -> Path:
    """Fetch and clip OSM-mapped channels intersecting the AOI."""
    try:
        from shapely.geometry import LineString, mapping
    except ImportError as exc:
        raise RuntimeError(
            "OSM waterway processing requires the geo spatial extra; install with "
            '`python -m pip install -e "./geo[spatial]"`.'
        ) from exc

    aoi = load_aoi_geometry(aoi_path)
    min_lon, min_lat, max_lon, max_lat = aoi.bounds
    query = urlencode({"bbox": f"{min_lon},{min_lat},{max_lon},{max_lat}"})
    url = f"{OSM_MAP_URL}?{query}"
    request = Request(url, headers={"User-Agent": "DrainWatch-Ai/1.0"})
    try:
        with urlopen(request, timeout=90) as response:
            document = ET.fromstring(response.read())
    except URLError as exc:
        raise RuntimeError(f"Unable to download OSM data for the AOI: {exc}") from exc
    except ET.ParseError as exc:
        raise ValueError("OSM map response was not valid XML") from exc

    nodes = {
        node.attrib["id"]: (float(node.attrib["lon"]), float(node.attrib["lat"]))
        for node in document.findall("./node")
    }
    features = []
    for way in document.findall("./way"):
        tags = {tag.attrib["k"]: tag.attrib["v"] for tag in way.findall("./tag")}
        waterway_type = tags.get("waterway")
        if waterway_type not in WATERWAY_TYPES:
            continue
        references = [node.attrib["ref"] for node in way.findall("./nd")]
        if len(references) < 2 or any(reference not in nodes for reference in references):
            continue
        line = LineString([nodes[reference] for reference in references])
        clipped = line.intersection(aoi)
        for part_index, part in enumerate(_line_parts(clipped), start=1):
            if part.is_empty or part.length == 0:
                continue
            way_id = way.attrib["id"]
            features.append(
                {
                    "type": "Feature",
                    "properties": {
                        "id": f"OSM-WAY-{way_id}-{part_index}",
                        "source": "OpenStreetMap",
                        "source_url": f"https://www.openstreetmap.org/way/{way_id}",
                        "license": "ODbL",
                        "waterway": waterway_type,
                        "name": tags.get("name"),
                        "status": "OSM mapped; not field verified",
                        "mock": False,
                    },
                    "geometry": mapping(part),
                }
            )

    if not features:
        raise ValueError(
            "No OSM-mapped waterways intersect the AOI; do not generate the channel fallback "
            "without manually verified channel data"
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    _write_geojson(output_path, features)
    return output_path


def _proxy_score(
    distance_m: float, relative_elevation_m: float, max_distance_m: float, rel_elev_m: float
) -> float:
    distance_score = max(0.0, 1.0 - distance_m / max_distance_m)
    elevation_score = max(
        0.0,
        min(1.0, 1.0 - max(relative_elevation_m, 0.0) / rel_elev_m),
    )
    return distance_score * elevation_score


def compute_exposure_proxy(
    dem_path: Path,
    aoi_path: Path,
    buildings_path: Path,
    out_dir: Path,
    max_distance_m: float = 250.0,
    rel_elev_m: float | None = None,
) -> Path:
    """Estimate building exposure near OSM waterways without claiming flood depths."""
    if max_distance_m <= 0:
        raise ValueError("Maximum channel distance must be greater than zero")
    if rel_elev_m is None:
        rel_elev_m = GeoConfig().rel_elevation_threshold_m
    if rel_elev_m <= 0:
        raise ValueError("Relative-elevation threshold must be greater than zero")
    if not dem_path.is_file():
        raise FileNotFoundError(f"Clipped DEM not found: {dem_path}")
    if not buildings_path.is_file():
        raise FileNotFoundError(f"Building footprints not found: {buildings_path}")

    try:
        import numpy as np
        import rasterio
        from pyproj import Transformer
        from shapely.geometry import shape
        from shapely.ops import transform as transform_geometry
    except ImportError as exc:
        raise RuntimeError(
            "Exposure proxy requires the geo spatial extra; install with "
            '`python -m pip install -e "./geo[spatial]"`.'
        ) from exc

    out_dir.mkdir(parents=True, exist_ok=True)
    waterways_path = fetch_osm_waterways(aoi_path, out_dir / "waterways.geojson")
    waterways = json.loads(waterways_path.read_text(encoding="utf-8"))["features"]
    buildings = json.loads(buildings_path.read_text(encoding="utf-8"))["features"]
    with rasterio.open(dem_path) as dem:
        if dem.crs is None:
            raise ValueError(f"DEM has no coordinate reference system: {dem_path}")
        if not dem.crs.is_projected or dem.crs.linear_units.lower() not in {"metre", "meter"}:
            raise ValueError(
                f"Exposure proxy requires a projected DEM measured in metres: {dem_path}"
            )
        project = Transformer.from_crs("EPSG:4326", dem.crs, always_xy=True).transform
        channel_features = [
            (
                feature["properties"],
                transform_geometry(project, shape(feature["geometry"])),
            )
            for feature in waterways
        ]
        exposed_features = []
        valid_buildings = 0
        skipped_elevation = 0
        for index, feature in enumerate(buildings, start=1):
            geometry = shape(feature["geometry"])
            centroid = transform_geometry(project, geometry.centroid)
            nearest_properties, nearest_channel = min(
                channel_features,
                key=lambda item: item[1].distance(centroid),
            )
            nearest_point = nearest_channel.interpolate(nearest_channel.project(centroid))
            distance_m = float(centroid.distance(nearest_channel))
            samples = list(
                dem.sample(
                    [(centroid.x, centroid.y), (nearest_point.x, nearest_point.y)], masked=True
                )
            )
            building_elevation, channel_elevation = samples[0][0], samples[1][0]
            if (
                np.ma.is_masked(building_elevation)
                or np.ma.is_masked(channel_elevation)
                or not np.isfinite(building_elevation)
                or not np.isfinite(channel_elevation)
            ):
                skipped_elevation += 1
                continue
            relative_elevation = float(building_elevation - channel_elevation)
            score = _proxy_score(distance_m, relative_elevation, max_distance_m, rel_elev_m)
            properties = dict(feature.get("properties") or {})
            properties.update(
                {
                    "id": f"BLD-{index:06d}",
                    "nearest_waterway_id": nearest_properties["id"],
                    "nearest_waterway_name": nearest_properties.get("name"),
                    "distance_to_waterway_m_estimate": round(distance_m, 2),
                    "relative_elevation_m_estimate": round(relative_elevation, 2),
                    "exposure_proxy_score_estimate": round(score, 4),
                    "exposed_proxy_estimate": distance_m <= max_distance_m
                    and relative_elevation <= rel_elev_m,
                    "method": EXPOSURE_METHOD,
                    "status": "provisional; terrain and OSM channel require field verification",
                    "mock": False,
                }
            )
            exposed_features.append(
                {
                    "type": "Feature",
                    "properties": properties,
                    "geometry": feature["geometry"],
                }
            )
            valid_buildings += 1

    output_path = out_dir / "building_exposure_proxy.geojson"
    _write_geojson(output_path, exposed_features)
    stats_path = out_dir / "exposure_proxy_stats.json"
    stats_path.write_text(
        json.dumps(
            {
                "method": EXPOSURE_METHOD,
                "source": "OpenStreetMap waterway ways and Mapzen/SRTM-derived DEM",
                "osm_waterways": len(waterways),
                "buildings_analyzed": valid_buildings,
                "buildings_skipped_nodata": skipped_elevation,
                "buildings_within_proxy_threshold": sum(
                    feature["properties"]["exposed_proxy_estimate"] for feature in exposed_features
                ),
                "max_distance_m_estimate": max_distance_m,
                "relative_elevation_threshold_m_estimate": rel_elev_m,
                "status": "estimate only; not hydraulic modelling or verified drainage coverage",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    render_flow_qa(
        aoi_path,
        None,
        waterways_path,
        buildings_path,
        out_dir / "exposure_proxy_qa.png",
        0,
        method_label="OSM WATERWAY FALLBACK (ESTIMATE)",
        line_label="mapped waterways, not field verified",
        show_catchments=False,
        extra_attribution="Waterways: © OpenStreetMap contributors (ODbL)",
    )
    return output_path
