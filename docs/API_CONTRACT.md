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
  "candidate_new_drain": false,
  "new_risk": 77.2,
  "rank_before": 1,
  "rank_after": 1,
  "mock": true
}
```

## `GET /api/reports?drain_id=`
Lists reports, optionally filtered by `drain_id`.

### Reporting behavior (BE-02)

- Supply both manual coordinates together, or omit both to use EXIF GPS. A complete
  manual pair overrides EXIF; coordinates from different sources are never mixed.
  Coordinates must be finite WGS84 values (latitude -90..90, longitude -180..180).
  Invalid/missing EXIF permits manual fallback; incomplete or invalid location returns 422.
- The nearest existing drain within `MATCH_RADIUS_M` (default 150 metres, inclusive)
  receives the report. Equal-distance ties use drain ID order. Repeated observations
  share the drain, but retain separate report IDs and history. This is not image
  deduplication or spam detection (STR-02).
- Unmatched reports have `drain_id=null`, `candidate_new_drain=true`, and
  `needs_review=true`. They do not automatically create drains. The derived candidate
  flag is included in both upload results and report history; no schema migration is needed.
- Accepted assessments update the matched drain's severity and rank. Assessments
  requiring review leave its existing score/rank unchanged. Report and drain updates
  commit together. Raw uploaded photo bytes are not retained.
- Before/after ranks use the same regional forecast and stable drain-ID tie order as
  `GET /api/drains`; `new_risk` for an unmatched location is only a heuristic estimate.
- Vision and regional rainfall run concurrently. `REPORT_ANALYSIS_TIMEOUT_SECONDS`
  defaults to 7 seconds, leaving headroom toward the under-8-second processing target.
  The deadline covers analysis after upload/validation, not the client's upload time.
  Provider failures return 503; expired analysis returns 504, with no report/drain write.
  A timed-out worker may finish its provider/cache operation in the background, but
  cannot later save a report or update a drain.
- The local regression suite checks persistence, ranking and timing with controlled
  providers. Real-photo end-to-end latency requires measurement against live services;
  the analysis deadline is not evidence of a successful live report within 8 seconds.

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

Selection is greedy by estimated exposure value per travel-plus-cleanup minute.
The next stop is recalculated from the crew's current location; ties prefer the
shorter travel time and then drain ID. Drains that cannot fit within the crew's
remaining time budget are returned in `unscheduled`. Zero crews is valid, and
cleanup durations, travel speed, and impact values are heuristic assumptions.

## `POST /api/simulate`
Request: `{ "rainfall_mm": 60.0, "cleaned_drain_ids": ["DRN-004", "DRN-001"] }`
Response: `{ "zones_before": <FeatureCollection>, "zones_after": <FeatureCollection>, "summary": { "avg_risk_before": 62.4, "avg_risk_after": 31.8, "homes_protected_estimate": 307, "note": "Heuristic estimate" } }`
Unknown or non-visible drain IDs in `cleaned_drain_ids` return `404`.

## `POST /api/cleanups` & `PATCH /api/cleanups/{id}/complete` & `GET /api/cleanups/report.pdf`
- `GET /api/cleanups?drain_id=`: lists visible cleanup jobs ordered newest first.
- `POST /api/cleanups`: `{ "drain_id": "DRN-004", "crew": "Crew 1" }` → returns cleanup job record (`before_report_id` populated from latest report if present).
- `PATCH /api/cleanups/{id}/complete`: optional multipart `after_image` → if omitted, marks completed (`verified=false`) and clears drain; if `after_image` is attached (`STR-01`), scores with `VisionProvider.score()`: confident clear assessments (`confidence >= 0.7`, `needs_review=false`, `severity <= 15`) set `verified=true`, `status="completed"`, and drop drain risk to `0`; low-confidence or still-blocked after-photos route to `status="needs_review"` (`drain.status="unverified"`) without dropping risk.
- `GET /api/cleanups/report.pdf` (`STR-03`): returns a downloadable `application/pdf` cleanup & priority summary report.

### Duplicate & Spam Detection (`STR-02`)
- `POST /api/reports` accepts optional `reporter_id` and returns additive fields `is_duplicate`, `duplicate_of_report_id`, `suspicious`, `spam_flags`, and `reporter_reputation`.
- Repeat photos at the same drain (`<= 500 m`) are merged (`is_duplicate=true`, `duplicate_photo_merged`) without overwriting drain severity; EXIF/manual GPS mismatches `> 500 m` (`exif_manual_gps_mismatch`), recycled photos `> 500 m` away (`recycled_image_far_location`), and high-frequency/repeat-flagged reporters (`low_reporter_reputation`) are flagged `suspicious=true` and `needs_review=true`. See [LIMITATIONS.md](LIMITATIONS.md) for false-positive behavior.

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
