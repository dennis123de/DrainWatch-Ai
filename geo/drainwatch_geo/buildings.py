"""Building footprints download and clipping stub (GEO-02)."""

from pathlib import Path


def fetch_buildings(aoi_path: Path, out_dir: Path) -> Path:
    """Fetch and clip Google/Microsoft building footprints to the AOI."""
    # TODO (GEO-02): query Open Buildings / ML Buildings and clip with geopandas
    target = out_dir / "buildings.geojson"
    print(f"[STUB] fetch_buildings: aoi={aoi_path} -> {target}")
    return target
