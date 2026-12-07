"""Flow direction, accumulation, and catchment delineation stub (GEO-03)."""

from pathlib import Path


def compute_flow(dem_path: Path, threshold: int, out_dir: Path) -> Path:
    """Resolve flats, compute flow direction/accumulation, and delineate catchments."""
    # TODO (GEO-03): implement with pysheds (or switch to OSM waterway distance fallback)
    target = out_dir / "catchments.geojson"
    print(f"[STUB] compute_flow: dem={dem_path}, threshold={threshold} -> {target}")
    return target
