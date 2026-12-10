"""Configuration for the DrainWatch geospatial pipeline."""

from pathlib import Path

from pydantic import BaseModel

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


class GeoConfig(BaseModel):
    """AOI, DEM, CRS, and exposure thresholds."""

    aoi_path: Path = REPOSITORY_ROOT / "geo" / "aoi" / "aoi.geojson"
    dem_source: str = "mapzen-terrain-tiles"
    target_crs: str = "EPSG:32631"  # UTM Zone 31N (Lagos)
    flow_accum_threshold: int = 100
    rel_elevation_threshold_m: float = 2.0
    channel_distance_threshold_m: float = 250.0
    output_dir: Path = REPOSITORY_ROOT / "data" / "processed"
