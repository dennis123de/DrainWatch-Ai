"""DEM download and clipping stub (GEO-02)."""

from pathlib import Path


def fetch_dem(aoi_path: Path, source: str, out_dir: Path) -> Path:
    """Download and clip DEM to the AOI polygon."""
    # TODO (GEO-02): fetch Copernicus GLO-30 / SRTM tile and clip with rasterio/gdalwarp
    target = out_dir / "dem_clipped.tif"
    print(f"[STUB] fetch_dem: aoi={aoi_path}, source={source} -> {target}")
    return target
