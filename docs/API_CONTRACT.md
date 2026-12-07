# API Contract

> [!IMPORTANT]
> This document is under review in **SETUP-03** and is not yet team-approved. All responses are JSON. Fields marked `estimate` are **heuristic estimates**, not hydraulic modelling.

Base URL (local): `http://localhost:8000`

## `GET /health`
Returns service health, version, and whether `DEMO_MODE` is active.
```json
{
  "status": "ok",
  "version": "0.1.0",
  "demo_mode": "mock",
  "vision_provider": "mock"
}
```

## `GET /api/drains?sort=risk&limit=50`
Returns list of drain objects sorted by `risk` (descending) or `severity`.
```json
[
  {
    "id": "DRN-004",
    "lat": 6.5068,
    "lon": 3.3445,
    "name": "MOCK - Lawanson Bus Stop Inlet",
    "severity": 90,
    "blockage_type": "plastic",
    "confidence": 0.94,
    "homes_exposed": 165,
    "criticality": 0.98,
    "risk": 78.6,
    "risk_breakdown": {
      "severity": 0.9,
      "criticality": 0.98,
      "rainfall": 0.84
    },
    "status": "reported",
    "last_report_at": "2026-12-06T16:10:00Z",
    "mock": true
  }
]
```

## `GET /api/drains/{id}`
Returns a single drain object with its `reports` history and `risk_breakdown`.

## `POST /api/reports`
Multipart form data: `image` (file), `lat` (float, optional if EXIF present), `lon` (float, optional if EXIF present), `note` (string, optional).
```json
{
  "report_id": "RPT-101",
  "drain_id": "DRN-004",
  "severity": 88,
  "blockage_type": "plastic",
  "confidence": 0.91,
  "reason": "Heavy plastic sachet accumulation blocking grate.",
  "needs_review": false,
  "new_risk": 77.2,
  "rank_before": 1,
  "rank_after": 1,
  "mock": true
}
```

## `GET /api/reports?drain_id=`
Lists reports, optionally filtered by `drain_id`.

## `GET /api/zones`
Returns a GeoJSON `FeatureCollection` of catchment/zone polygons with computed heuristic `risk` (0–100), `homes_exposed`, and `drain_count`.

## `GET /api/rainfall?lat=6.5&lon=3.35`
```json
{
  "source": "MOCK_OPEN_METEO_PLACEHOLDER",
  "mock": true,
  "fetched_at": "2026-12-07T00:00:00Z",
  "hourly": [{ "t": "2026-12-07T00:00:00Z", "mm": 1.2 }],
  "total_24h_mm": 42.0,
  "total_72h_mm": 78.5
}
```

## `POST /api/optimise`
Request:
```json
{
  "crews": 3,
  "hours": 8,
  "rainfall_mm": 42.0,
  "start": { "lat": 6.50, "lon": 3.35 }
}
```
Response:
```json
{
  "plan": [
    {
      "crew": "Crew 1",
      "order": [
        { "drain_id": "DRN-004", "eta_min": 8, "duration_min": 111 }
      ]
    }
  ],
  "homes_protected_estimate": 310,
  "risk_reduced": 42.5,
  "unscheduled": ["DRN-005"],
  "assumptions": {
    "travel_speed_kmh": 15.0,
    "cleanup_base_min": 30,
    "cleanup_severity_min": 90,
    "note": "Heuristic estimate only, not hydraulic modelling."
  }
}
```

## `POST /api/simulate`
Request: `{ "rainfall_mm": 60.0, "cleaned_drain_ids": ["DRN-004", "DRN-001"] }`
Response: `{ "zones_before": <FeatureCollection>, "zones_after": <FeatureCollection>, "summary": { "avg_risk_before": 62.4, "avg_risk_after": 31.8, "homes_protected_estimate": 307, "note": "Heuristic estimate" } }`

## `POST /api/cleanups` & `PATCH /api/cleanups/{id}/complete`
- `POST /api/cleanups`: `{ "drain_id": "DRN-004", "crew": "Crew 1" }` → returns cleanup job record.
- `PATCH /api/cleanups/{id}/complete`: optional multipart `after_image` → marks cleanup completed, updates `verified` state, lowers drain risk.

## `GET /api/impact`
```json
{
  "drains_cleared": 1,
  "homes_protected_estimate": 38,
  "waste_removed_kg_estimate": 15.0,
  "assumptions": {
    "drain_volume_assumption_kg": 75.0,
    "note": "All impact numbers are heuristic estimates."
  }
}
```
