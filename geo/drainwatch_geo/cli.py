"""Typer CLI entrypoint for the DrainWatch geospatial pipeline."""

from pathlib import Path

import typer

from drainwatch_geo.buildings import fetch_buildings as _fetch_buildings
from drainwatch_geo.config import GeoConfig
from drainwatch_geo.criticality import compute_criticality as _compute_criticality
from drainwatch_geo.dem import fetch_dem as _fetch_dem
from drainwatch_geo.export import export_outputs as _export_outputs
from drainwatch_geo.flow import compute_flow as _compute_flow

app = typer.Typer(help="DrainWatch AI geospatial pipeline CLI.")


@app.command("fetch-dem")
def fetch_dem(
    aoi: Path = typer.Option(GeoConfig().aoi_path, help="Path to AOI GeoJSON"),
    source: str = typer.Option(GeoConfig().dem_source, help="DEM source identifier"),
    target_crs: str = typer.Option(GeoConfig().target_crs, help="Output raster CRS"),
    out_dir: Path = typer.Option(GeoConfig().output_dir, help="Output directory"),
) -> None:
    """Download and clip DEM to the AOI."""
    _fetch_dem(aoi, source, out_dir, target_crs)


@app.command("fetch-buildings")
def fetch_buildings(
    aoi: Path = typer.Option(GeoConfig().aoi_path, help="Path to AOI GeoJSON"),
    out_dir: Path = typer.Option(GeoConfig().output_dir, help="Output directory"),
) -> None:
    """Download and clip building footprints to the AOI."""
    _fetch_buildings(aoi, out_dir)


@app.command("flow")
def flow(
    dem: Path = typer.Option(Path("../data/processed/dem_clipped.tif"), help="Clipped DEM path"),
    threshold: int = typer.Option(GeoConfig().flow_accum_threshold, help="Flow accum threshold"),
    out_dir: Path = typer.Option(GeoConfig().output_dir, help="Output directory"),
) -> None:
    """Derive flow direction, accumulation, and catchments."""
    _compute_flow(dem, threshold, out_dir)


@app.command("criticality")
def criticality(
    drains: Path = typer.Option(Path("../data/sample/drains.geojson"), help="Drains GeoJSON"),
    buildings: Path = typer.Option(Path("../data/processed/buildings.geojson"), help="Buildings"),
    catchments: Path = typer.Option(
        Path("../data/processed/catchments.geojson"), help="Catchments"
    ),
    rel_elev_m: float = typer.Option(GeoConfig().rel_elevation_threshold_m, help="Rel elev (m)"),
    out_dir: Path = typer.Option(GeoConfig().output_dir, help="Output directory"),
) -> None:
    """Compute per-drain homes_exposed and criticality."""
    _compute_criticality(drains, buildings, catchments, rel_elev_m, out_dir)


@app.command("export")
def export(
    out_dir: Path = typer.Option(GeoConfig().output_dir, help="Output directory"),
) -> None:
    """Export final GeoJSON layers for the backend."""
    _export_outputs(out_dir)


if __name__ == "__main__":
    app()
