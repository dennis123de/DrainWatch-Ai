"""Satellite-backed visual QA artifacts for provisional flow results."""

from __future__ import annotations

import io
import json
import math
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from drainwatch_geo.aoi import load_aoi_geometry

ESRI_IMAGERY_URL = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile"
)
ESRI_IMAGERY_ATTRIBUTION = "Imagery: Esri, Vantor, Earthstar Geographics, GIS User Community"


def _world_pixel(longitude: float, latitude: float, zoom: int) -> tuple[float, float]:
    world_size = 256 * (1 << zoom)
    latitude = min(85.05112878, max(-85.05112878, latitude))
    x = (longitude + 180.0) / 360.0 * world_size
    radians = math.radians(latitude)
    y = (1.0 - math.asinh(math.tan(radians)) / math.pi) / 2.0 * world_size
    return x, y


def _polygon_parts(geometry):
    if geometry.geom_type == "Polygon":
        yield geometry
    elif geometry.geom_type in {"MultiPolygon", "GeometryCollection"}:
        for part in geometry.geoms:
            yield from _polygon_parts(part)


def _line_parts(geometry):
    if geometry.geom_type == "LineString":
        yield geometry
    elif geometry.geom_type in {"MultiLineString", "GeometryCollection"}:
        for part in geometry.geoms:
            yield from _line_parts(part)


def render_flow_qa(
    aoi_path: Path,
    catchments_path: Path | None,
    streams_path: Path,
    buildings_path: Path,
    output_path: Path,
    threshold: int,
    *,
    method_label: str = "PROVISIONAL D8 QA",
    line_label: str | None = None,
    show_catchments: bool = True,
    extra_attribution: str = "",
) -> Path:
    """Draw catchments, streams, and footprints over Esri World Imagery tiles."""
    try:
        from PIL import Image, ImageDraw
        from shapely.geometry import shape
    except ImportError as exc:
        raise RuntimeError(
            "Flow QA rendering requires Pillow and the geo spatial extra; install with "
            '`python -m pip install -e "./geo[spatial]"`.'
        ) from exc

    aoi = load_aoi_geometry(aoi_path)

    catchments = (
        json.loads(catchments_path.read_text(encoding="utf-8"))
        if catchments_path is not None
        else {"features": []}
    )
    streams = json.loads(streams_path.read_text(encoding="utf-8"))
    buildings = json.loads(buildings_path.read_text(encoding="utf-8"))
    bounds = aoi.bounds

    zoom = 16
    while True:
        min_x, max_y = _world_pixel(bounds[0], bounds[1], zoom)
        max_x, min_y = _world_pixel(bounds[2], bounds[3], zoom)
        min_tile_x = math.floor(min_x / 256)
        max_tile_x = math.ceil(max_x / 256) - 1
        min_tile_y = math.floor(min_y / 256)
        max_tile_y = math.ceil(max_y / 256) - 1
        tile_count = (max_tile_x - min_tile_x + 1) * (max_tile_y - min_tile_y + 1)
        if tile_count <= 64:
            break
        if zoom == 12:
            raise ValueError("AOI is too large to fetch a bounded set of satellite QA tiles")
        zoom -= 1

    imagery = Image.new(
        "RGB",
        ((max_tile_x - min_tile_x + 1) * 256, (max_tile_y - min_tile_y + 1) * 256),
    )
    for tile_y in range(min_tile_y, max_tile_y + 1):
        for tile_x in range(min_tile_x, max_tile_x + 1):
            url = f"{ESRI_IMAGERY_URL}/{zoom}/{tile_y}/{tile_x}"
            request = Request(url, headers={"User-Agent": "DrainWatch-Ai/1.0"})
            try:
                with (
                    urlopen(request, timeout=60) as response,
                    Image.open(io.BytesIO(response.read())) as source_tile,
                ):
                    tile = source_tile.convert("RGB")
            except URLError as exc:
                raise RuntimeError(f"Unable to download satellite QA tile {url}: {exc}") from exc
            imagery.paste(
                tile,
                ((tile_x - min_tile_x) * 256, (tile_y - min_tile_y) * 256),
            )

    origin_x = min_tile_x * 256
    origin_y = min_tile_y * 256

    def image_points(coordinates):
        points: list[tuple[int, int]] = []
        for longitude, latitude, *_ in coordinates:
            x, y = _world_pixel(longitude, latitude, zoom)
            points.append((round(x - origin_x), round(y - origin_y)))
        return points

    overlay = Image.new("RGBA", imagery.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for feature in catchments.get("features", []):
        geometry = shape(feature["geometry"])
        for polygon in _polygon_parts(geometry):
            draw.polygon(
                image_points(polygon.exterior.coords),
                fill=(0, 145, 255, 65),
                outline=(0, 190, 255, 230),
            )
    for feature in buildings.get("features", []):
        geometry = shape(feature["geometry"])
        for polygon in _polygon_parts(geometry):
            draw.polygon(
                image_points(polygon.exterior.coords),
                fill=(255, 205, 0, 45),
                outline=(255, 220, 0, 135),
            )
    for feature in streams.get("features", []):
        geometry = shape(feature["geometry"])
        for line in _line_parts(geometry):
            draw.line(image_points(line.coords), fill=(20, 255, 170, 255), width=3)
    for polygon in _polygon_parts(aoi):
        draw.line(
            image_points(polygon.exterior.coords),
            fill=(255, 255, 255, 255),
            width=2,
        )

    combined = Image.alpha_composite(imagery.convert("RGBA"), overlay)
    crop_box = (
        max(0, math.floor(min_x - origin_x)),
        max(0, math.floor(min_y - origin_y)),
        min(combined.width, math.ceil(max_x - origin_x)),
        min(combined.height, math.ceil(max_y - origin_y)),
    )
    cropped = combined.crop(crop_box)
    panel_height = 54
    result = Image.new("RGBA", (cropped.width, cropped.height + panel_height), (20, 25, 30, 255))
    result.paste(cropped, (0, 0))
    legend = ImageDraw.Draw(result)
    legend.rectangle(
        (0, cropped.height, result.width, result.height),
        fill=(20, 25, 30, 235),
    )
    legend.text(
        (8, cropped.height + 5),
        f"{method_label} | "
        f"{'Blue: catchments | ' if show_catchments else ''}"
        f"Green: {line_label or f'flow lines (threshold {threshold})'} | Gold: footprints",
        fill=(255, 255, 255, 255),
    )
    legend.text(
        (8, cropped.height + 27),
        " | ".join(item for item in (ESRI_IMAGERY_ATTRIBUTION, extra_attribution) if item),
        fill=(255, 255, 255, 255),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.convert("RGB").save(output_path, format="PNG", optimize=True)
    return output_path
