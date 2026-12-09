# Data Sources & AOI Decision

## AOI Decision (`GEO-01`)
- **Selected focus:** Bode Thomas drainage corridor, Surulere, Lagos. The committed polygon in `geo/aoi/aoi.geojson` is a provisional operational study area, not a measured watershed boundary.
- **Why this area:** A 29 June 2026 Pulse report documents recurrent flooding on Bode Thomas and adjoining Surulere roads during prolonged rainfall ([report](https://www.pulse.ng/story/flood-prone-areas-lagos-2026062915320028737)). The mapped Bode Thomas Street is an accessible urban corridor ([OpenStreetMap way 280398140](https://www.openstreetmap.org/way/280398140)); its mapped extent was buffered approximately 250 m to define a bounded field/analysis area.
- **Terrain check:** Open-Meteo's elevation service returned 5–7 m for five points around this study polygon ([query](https://api.open-meteo.com/v1/elevation?latitude=6.4858,6.4858,6.4926,6.4926,6.4892&longitude=3.3461,3.3636,3.3461,3.3636,3.3548); accessed 2026-12-09). This approximately 2 m sampled relief is not sufficient evidence to claim that separate catchments can be resolved with a coarse DEM over flat Lagos terrain.
- **Decision and limitation:** Use this bounded area as the initial Surulere focus because it has documented flooding and an identifiable, accessible drainage corridor. Treat the catchment boundary, flow routing, and building coverage as unverified. Issue #7 must QA DEM-derived flow paths; if they do not produce a defensible catchment, use the documented fallback exposure proxy and describe it as an estimate. Do not present this polygon as a hydrologically validated catchment or infer building counts from the sample mocks.

## Datasets

| Dataset | Source | URL Placeholder | Licence | How Used | Known Limits |
| --- | --- | --- | --- | --- | --- |
| **Elevation (DEM)** | Copernicus GLO-30 / NASA SRTM (~30 m) | `https://opentopography.org/` | Open / CC-BY-4.0 (Copernicus) | Flow direction, accumulation, catchments, relative elevation | Coarse 30 m grid over very flat Lagos terrain; reliable at neighbourhood scale only |
| **Building Footprints** | Google Open Buildings v3 / Microsoft Global ML Buildings | `https://sites.research.google/open-buildings/` | CC-BY-4.0 / ODbL | Count `homes_exposed` downstream of each drain | May miss informal structures or recent construction |
| **Rainfall Forecast** | Open-Meteo Forecast API (no API key) | `https://api.open-meteo.com/v1/forecast` | CC-BY-4.0 | 24h and 72h rainfall totals for risk index | Coarse grid forecast; local convective storms can differ |
| **Waterways & Drains** | OpenStreetMap (Overpass / `osmnx`) + Field Survey | `https://overpass-api.de/` | ODbL | Seed channels and culverts (`drains.geojson`) | Urban micro-drains are poorly mapped in OSM |
| **Street Imagery (Optional)** | Mapillary | `https://www.mapillary.com/` | CC-BY-SA | Spot-check drain locations remotely | Coverage varies by street |
| **Map Tiles** | OpenStreetMap Standard / Carto Positron | `https://tile.openstreetmap.org/{z}/{x}/{y}.png` | ODbL | Basemap in Leaflet UI | Must respect [OSM Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/) (User-Agent, no heavy scraping) |
