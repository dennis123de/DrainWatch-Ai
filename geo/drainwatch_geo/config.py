"""Configuration for the DrainWatch geospatial pipeline."""

from pathlib import Path

from pydantic import BaseModel


class GeoConfig(BaseModel):
    """AOI, DEM, CRS, and exposure thresholds."""

    aoi_path: Path = Path("aoi/aoi.example.geojson")
    dem_source: str = "copernicus-glo30"
    target_crs: str = "EPSG:32631"  # UTM Zone 31N (Lagos)
    flow_accum_threshold: int = 100
    rel_elevation_threshold_m: float = 2.0
    output_dir: Path = Path("../data/processed")
