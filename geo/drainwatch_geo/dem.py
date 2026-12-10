"""Download and clip public Mapzen terrain tiles for the AOI."""

import math
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import Request, urlopen

from drainwatch_geo.aoi import load_aoi_geometry

TERRAIN_TILE_ZOOM = 12
TERRAIN_TILE_URL = "https://elevation-tiles-prod.s3.amazonaws.com/geotiff"
TERRAIN_SOURCE = "mapzen-terrain-tiles"


def _tile_x(longitude: float, zoom: int) -> int:
    return min((1 << zoom) - 1, max(0, int((longitude + 180.0) / 360.0 * (1 << zoom))))


def _tile_y(latitude: float, zoom: int) -> int:
    latitude = min(85.05112878, max(-85.05112878, latitude))
    radians = math.radians(latitude)
    value = (1.0 - math.asinh(math.tan(radians)) / math.pi) / 2.0
    return min((1 << zoom) - 1, max(0, int(value * (1 << zoom))))


def _terrain_tiles(bounds: tuple[float, float, float, float]) -> list[tuple[int, int]]:
    min_lon, min_lat, max_lon, max_lat = bounds
    min_x = _tile_x(min_lon, TERRAIN_TILE_ZOOM)
    max_x = _tile_x(max_lon, TERRAIN_TILE_ZOOM)
    min_y = _tile_y(max_lat, TERRAIN_TILE_ZOOM)
    max_y = _tile_y(min_lat, TERRAIN_TILE_ZOOM)
    return [(x, y) for x in range(min_x, max_x + 1) for y in range(min_y, max_y + 1)]


def fetch_dem(
    aoi_path: Path,
    source: str,
    out_dir: Path,
    target_crs: str = "EPSG:32631",
) -> Path:
    """Download and clip DEM to the AOI polygon."""
    if source != TERRAIN_SOURCE:
        raise ValueError(f"Unsupported DEM source {source!r}; use {TERRAIN_SOURCE!r}")

    try:
        import numpy as np
        import rasterio
        from rasterio.io import MemoryFile
        from rasterio.mask import mask
        from rasterio.merge import merge
        from rasterio.transform import array_bounds
        from rasterio.warp import Resampling, calculate_default_transform, reproject, transform_geom
        from shapely.geometry import mapping
    except ImportError as exc:
        raise RuntimeError(
            "DEM processing requires the geo spatial extra; install with "
            '`python -m pip install -e "./geo[spatial]"`.'
        ) from exc

    aoi = load_aoi_geometry(aoi_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "dem_clipped.tif"
    tile_paths: list[Path] = []

    with TemporaryDirectory(prefix="drainwatch-dem-", dir=out_dir) as temporary_dir:
        temp_dir = Path(temporary_dir)
        for x, y in _terrain_tiles(aoi.bounds):
            tile_path = temp_dir / f"{TERRAIN_TILE_ZOOM}-{x}-{y}.tif"
            url = f"{TERRAIN_TILE_URL}/{TERRAIN_TILE_ZOOM}/{x}/{y}.tif"
            request = Request(url, headers={"User-Agent": "DrainWatch-Ai/1.0"})
            try:
                with urlopen(request, timeout=60) as response, tile_path.open("wb") as tile_file:
                    while chunk := response.read(1024 * 1024):
                        tile_file.write(chunk)
            except URLError as exc:
                raise RuntimeError(f"Unable to download DEM tile {url}: {exc}") from exc
            tile_paths.append(tile_path)

        with ExitStack() as stack:
            datasets = [stack.enter_context(rasterio.open(path)) for path in tile_paths]
            source_crs = datasets[0].crs
            nodata = datasets[0].nodata if datasets[0].nodata is not None else -32768
            mosaic, mosaic_transform = merge(datasets, nodata=nodata)
            profile = datasets[0].profile.copy()
            profile.pop("blockxsize", None)
            profile.pop("blockysize", None)
            profile.pop("tiled", None)
            profile.update(
                width=mosaic.shape[2],
                height=mosaic.shape[1],
                transform=mosaic_transform,
                nodata=nodata,
            )
            projected_aoi = [transform_geom("EPSG:4326", source_crs, mapping(aoi))]

            with (
                MemoryFile() as memory_file,
                memory_file.open(**profile) as mosaic_dataset,
            ):
                mosaic_dataset.write(mosaic)
                clipped, clipped_transform = mask(
                    mosaic_dataset,
                    projected_aoi,
                    crop=True,
                    nodata=nodata,
                )

        min_x, min_y, max_x, max_y = array_bounds(
            clipped.shape[1], clipped.shape[2], clipped_transform
        )
        destination_transform, width, height = calculate_default_transform(
            source_crs,
            target_crs,
            clipped.shape[2],
            clipped.shape[1],
            min_x,
            min_y,
            max_x,
            max_y,
        )
        projected = np.full(
            (clipped.shape[0], height, width),
            nodata,
            dtype=clipped.dtype,
        )
        reproject(
            source=clipped,
            destination=projected,
            src_transform=clipped_transform,
            src_crs=source_crs,
            src_nodata=nodata,
            dst_transform=destination_transform,
            dst_crs=target_crs,
            dst_nodata=nodata,
            resampling=Resampling.bilinear,
        )

        output_path = temp_dir / "dem_clipped.tif"
        profile.update(
            driver="GTiff",
            width=width,
            height=height,
            crs=target_crs,
            transform=destination_transform,
            compress="deflate",
        )
        with rasterio.open(output_path, "w", **profile) as output:
            output.write(projected)
            output.update_tags(
                source="Mapzen Terrain Tiles",
                source_url=TERRAIN_TILE_URL,
                source_attribution="SRTM data courtesy of the U.S. Geological Survey",
                source_resolution="Underlying terrain source is nominally 30 m; tile pixels are resampled.",
            )
        output_path.replace(target)

    print(f"Clipped {len(tile_paths)} terrain tile(s) to {target} in {target_crs}")
    return target
