# Data Sources & AOI Decision

## AOI Decision (`GEO-01` — PLACEHOLDER)
- **Chosen catchment:** PLACEHOLDER (to be selected and recorded in `GEO-01` on Day 1; sample mocks use a Surulere-area bounding box).
- **Criteria:** Known flood history, enough relief to separate catchments, building coverage, drains reachable on foot, a few hundred to a few thousand buildings.

## Datasets

| Dataset | Source | URL Placeholder | Licence | How Used | Known Limits |
| --- | --- | --- | --- | --- | --- |
| **Elevation (DEM)** | Copernicus GLO-30 / NASA SRTM (~30 m) | `https://opentopography.org/` | Open / CC-BY-4.0 (Copernicus) | Flow direction, accumulation, catchments, relative elevation | Coarse 30 m grid over very flat Lagos terrain; reliable at neighbourhood scale only |
| **Building Footprints** | Google Open Buildings v3 / Microsoft Global ML Buildings | `https://sites.research.google/open-buildings/` | CC-BY-4.0 / ODbL | Count `homes_exposed` downstream of each drain | May miss informal structures or recent construction |
| **Rainfall Forecast** | Open-Meteo Forecast API (no API key) | `https://api.open-meteo.com/v1/forecast` | CC-BY-4.0 | 24h and 72h rainfall totals for risk index | Coarse grid forecast; local convective storms can differ |
| **Waterways & Drains** | OpenStreetMap (Overpass / `osmnx`) + Field Survey | `https://overpass-api.de/` | ODbL | Seed channels and culverts (`drains.geojson`) | Urban micro-drains are poorly mapped in OSM |
| **Street Imagery (Optional)** | Mapillary | `https://www.mapillary.com/` | CC-BY-SA | Spot-check drain locations remotely | Coverage varies by street |
| **Map Tiles** | OpenStreetMap Standard / Carto Positron | `https://tile.openstreetmap.org/{z}/{x}/{y}.png` | ODbL | Basemap in Leaflet UI | Must respect [OSM Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/) (User-Agent, no heavy scraping) |
