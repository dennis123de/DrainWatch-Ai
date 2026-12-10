"""Download and clip Microsoft Global ML building footprints."""

from __future__ import annotations

import csv
import gzip
import io
import json
import math
import os
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.error import URLError
from urllib.request import Request, urlopen

from drainwatch_geo.aoi import load_aoi_geometry

if TYPE_CHECKING:
    from shapely.geometry.base import BaseGeometry


BUILDING_INDEX_URL = "https://bfppub.blob.core.windows.net/%24web/2026-11-12/dataset-links.csv"
BUILDING_ZOOM = 9
BUILDING_COUNTRY = "Nigeria"
BUILDING_SOURCE = "Microsoft Global ML Building Footprints"
BUILDING_LICENSE = "CDLA Permissive 2.0"


def _tile_x(longitude: float, zoom: int) -> int:
    return min((1 << zoom) - 1, max(0, int((longitude + 180.0) / 360.0 * (1 << zoom))))


def _tile_y(latitude: float, zoom: int) -> int:
    latitude = min(85.05112878, max(-85.05112878, latitude))
    radians = math.radians(latitude)
    value = (1.0 - math.asinh(math.tan(radians)) / math.pi) / 2.0
    return min((1 << zoom) - 1, max(0, int(value * (1 << zoom))))


def _quadkey(x: int, y: int, zoom: int) -> str:
    digits = []
    for level in range(zoom, 0, -1):
        mask = 1 << (level - 1)
        digit = int(bool(x & mask)) + 2 * int(bool(y & mask))
        digits.append(str(digit))
    return "".join(digits)


def _intersecting_quadkeys(bounds: tuple[float, float, float, float]) -> set[str]:
    min_lon, min_lat, max_lon, max_lat = bounds
    min_x = _tile_x(min_lon, BUILDING_ZOOM)
    max_x = _tile_x(max_lon, BUILDING_ZOOM)
    min_y = _tile_y(max_lat, BUILDING_ZOOM)
    max_y = _tile_y(min_lat, BUILDING_ZOOM)
    return {
        _quadkey(x, y, BUILDING_ZOOM)
        for x in range(min_x, max_x + 1)
        for y in range(min_y, max_y + 1)
    }


def _find_building_shards(quadkeys: set[str]) -> list[dict[str, str]]:
    request = Request(BUILDING_INDEX_URL, headers={"User-Agent": "DrainWatch-Ai/1.0"})
    try:
        with (
            urlopen(request, timeout=60) as response,
            io.TextIOWrapper(response, encoding="utf-8") as text,
        ):
            reader = csv.DictReader(text)
            return [
                row
                for row in reader
                if row.get("Location") == BUILDING_COUNTRY
                and row.get("QuadKey") in quadkeys
                and row.get("Url")
            ]
    except URLError as exc:
        raise RuntimeError(f"Unable to read Microsoft building index: {exc}") from exc


def _polygonal_intersection(geometry: BaseGeometry, aoi: BaseGeometry) -> BaseGeometry | None:
    from shapely.geometry import GeometryCollection, MultiPolygon, Polygon
    from shapely.ops import unary_union

    clipped = geometry.intersection(aoi)
    if clipped.is_empty or clipped.area <= 0:
        return None
    if isinstance(clipped, (Polygon, MultiPolygon)):
        return clipped
    if isinstance(clipped, GeometryCollection):
        polygons = [
            part
            for part in clipped.geoms
            if isinstance(part, (Polygon, MultiPolygon)) and part.area > 0
        ]
        return unary_union(polygons) if polygons else None
    return None


def fetch_buildings(aoi_path: Path, out_dir: Path) -> Path:
    """Fetch Microsoft Nigeria footprint tiles and clip features to the AOI."""
    try:
        from shapely.geometry import mapping, shape
    except ImportError as exc:
        raise RuntimeError(
            "Building clipping requires the geo spatial extra; install with "
            '`python -m pip install -e "./geo[spatial]"`.'
        ) from exc

    aoi = load_aoi_geometry(aoi_path)
    shards = _find_building_shards(_intersecting_quadkeys(aoi.bounds))
    if not shards:
        raise FileNotFoundError(f"No {BUILDING_COUNTRY} building-footprint tile covers {aoi_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "buildings.geojson"
    temporary_path: Path | None = None
    feature_count = 0

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            prefix=".buildings-",
            suffix=".tmp",
            dir=out_dir,
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write('{"type":"FeatureCollection","features":[')
            for shard in shards:
                request = Request(shard["Url"], headers={"User-Agent": "DrainWatch-Ai/1.0"})
                try:
                    with (
                        urlopen(request, timeout=120) as response,
                        gzip.GzipFile(fileobj=response, mode="rb") as compressed,
                    ):
                        for line in compressed:
                            source_feature = json.loads(line)
                            source_geometry = shape(source_feature["geometry"])
                            clipped = _polygonal_intersection(source_geometry, aoi)
                            if clipped is None:
                                continue

                            properties = source_feature.get("properties") or {}
                            output_feature = {
                                "type": "Feature",
                                "id": f"BLD-{feature_count + 1:08d}",
                                "properties": {
                                    "source": BUILDING_SOURCE,
                                    "license": BUILDING_LICENSE,
                                    "mock": False,
                                    "confidence": properties.get("confidence"),
                                    "height": properties.get("height"),
                                },
                                "geometry": mapping(clipped),
                            }
                            if feature_count:
                                temporary.write(",")
                            json.dump(output_feature, temporary, separators=(",", ":"))
                            feature_count += 1
                except URLError as exc:
                    raise RuntimeError(
                        f"Unable to download Microsoft building shard {shard['Url']}: {exc}"
                    ) from exc
            temporary.write("]}\n")

        if temporary_path is None:
            raise RuntimeError("Could not create temporary building output")
        os.replace(temporary_path, target)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    print(f"Clipped {feature_count} building footprint(s) from {len(shards)} tile(s) to {target}")
    return target
