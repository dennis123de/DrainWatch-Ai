"""Export pipeline outputs matching the backend geo_loader contract."""

from pathlib import Path


def export_outputs(out_dir: Path) -> list[Path]:
    """Validate and summarise drains.geojson, catchments.geojson, buildings_exposure.geojson."""
    # TODO (GEO-05): validate schema of exported GeoJSON files for backend geo_loader
    expected = [
        out_dir / "drains.geojson",
        out_dir / "catchments.geojson",
        out_dir / "buildings_exposure.geojson",
    ]
    print(f"[STUB] export_outputs: target files in {out_dir}: {[p.name for p in expected]}")
    return expected
