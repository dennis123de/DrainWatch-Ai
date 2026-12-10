# Data Directory

> [!IMPORTANT]
> **Never commit large raw or processed geospatial files, model weights, or photo sets.** `data/raw/` and `data/processed/` are gitignored. Only small, synthetic `MOCK` files live in `data/sample/`.

## Directory Layout

- `data/raw/` — Downloaded DEMs, building footprints, OSM extracts (gitignored)
- `data/processed/` — Clipped rasters, flow accumulation grids, generated `drains.geojson`, `catchments.geojson`, `buildings_exposure.geojson` (gitignored)
- `data/sample/` — Small committed **MOCK** files (`drains.geojson`, `zones.geojson`, `rainfall.json`) used on Day 0, in tests, and in `DEMO_MODE=mock`

## What to Download & How to Clip to the AOI

1. **Choose the AOI (`GEO-01`):** Place your chosen catchment polygon in `geo/aoi/aoi.geojson` (see `geo/aoi/aoi.example.geojson`).
2. **Elevation (DEM):**
   - Source: Copernicus GLO-30 DEM (`30 m`) or NASA SRTM (`30 m`).
   - Download via `geo fetch-dem --aoi geo/aoi/aoi.geojson` (once `GEO-02` is implemented) or manually from OpenTopography / Copernicus Data Space and clip with `gdalwarp -cutline geo/aoi/aoi.geojson -crop_to_cutline input.tif data/processed/dem_clipped.tif`.
3. **Building Footprints:**
   - Source: Google Open Buildings v3 or Microsoft Global ML Building Footprints.
   - Clip to the AOI bounding box/polygon into `data/processed/buildings.geojson`.
4. **Waterways & Drains:**
   - After installing `geo` with its spatial dependencies, run `drainwatch-geo fetch-drains` to fetch OSM street junctions and mapped waterway crossings. The generated `data/processed/drains.geojson` contains provisional candidates, not field-verified drains; validate them on foot before operational use.
   - OSM currently has no explicitly tagged drain/culvert nodes in the Bode Thomas AOI. Do not treat every road junction as a confirmed inlet.
5. **Rainfall:**
   - Fetched live from Open-Meteo (`https://api.open-meteo.com/v1/forecast`, no API key required).

## GDAL / Rasterio Install Notes

Installing `rasterio` and `gdal` from source on Windows or macOS can fail without system C++ / GDAL libraries.

- **Recommended (conda / mamba / micromamba):**
  ```bash
  conda create -n drainwatch python=3.11 gdal rasterio geopandas shapely pysheds typer -c conda-forge
  conda activate drainwatch
  ```
- **pip on Linux/macOS/Windows:** Prebuilt wheels on PyPI work for Python 3.11–3.12 on most platforms (`pip install -e "./geo[spatial]"`). If wheel builds fail, use the Docker option below.
- **Docker option (for `geo/`):**
  ```bash
  docker run --rm -v "$PWD:/app" -w /app/geo ghcr.io/osgeo/gdal:ubuntu-small-latest bash -c "pip install -e . && drainwatch-geo --help"
  ```
