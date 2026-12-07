# Architecture

## System Components

1. **Frontend (`frontend/`):** Mobile-first React + Vite + TypeScript + Tailwind CSS + Leaflet SPA. Renders the risk map, photo report flow, crew planner, what-if rainfall simulator, and impact summary. Falls back to cached mock data if the API is unreachable.
2. **Backend (`backend/`):** FastAPI service with SQLite (`SQLAlchemy` / `SQLModel`), vision provider abstraction (`mock` + real provider), Open-Meteo rainfall client with cache/fallback, heuristic risk engine, greedy crew optimiser, and impact/simulation endpoints.
3. **Geo Pipeline (`geo/`):** Offline Python CLI (`drainwatch_geo`) using `rasterio`, `geopandas`, `shapely`, and flow-accumulation tools (`pysheds`) to derive `drains.geojson`, `catchments.geojson`, and `buildings_exposure.geojson` for the AOI.

## Data Flow

`photo + GPS` → `vision severity` → `match to drain/catchment` → `criticality × rainfall` → `risk index` → `crew optimiser` → `map + cleanup list`

```mermaid
flowchart LR
    User["Citizen / Field Worker (Mobile)"] -->|"Photo + GPS"| API["FastAPI Backend"]
    API -->|"Image bytes"| Vision["Vision Provider (AI / Mock)"]
    Vision -->|"Severity + Type + Confidence"| API
    API -->|"Nearest drain match"| DB[("SQLite + GeoJSON AOI")]
    Weather["Open-Meteo Forecast"] -->|"24h / 72h mm"| API
    Geo["Geo Pipeline (Offline CLI)"] -->|"criticality & homes_exposed"| DB
    DB --> Risk["Heuristic Risk Engine"]
    Risk -->|"Ranked Drains & Zones"| UI["React + Leaflet UI"]
    Risk --> Opt["Greedy Crew Optimiser"]
    Opt -->|"Ordered Routes"| UI
```
