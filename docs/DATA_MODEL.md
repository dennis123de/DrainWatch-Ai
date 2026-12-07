# Data Model

All entities are persisted in SQLite (`backend/app/models.py`) and exposed via Pydantic v2 schemas (`backend/app/schemas.py`).

## Entities

### `Drain`
- `id` (str, PK, e.g. `DRN-001`)
- `lat` (float), `lon` (float)
- `name` (str | null)
- `catchment_id` (str | null)
- `severity` (float 0–100 | null)
- `blockage_type` (enum: `plastic` | `sediment` | `mixed` | `vegetation` | `other` | `none`)
- `confidence` (float 0–1)
- `homes_exposed` (int)
- `criticality` (float 0–1)
- `status` (enum: `reported` | `scheduled` | `cleared` | `unverified`)
- `last_report_at` (datetime | null)
- `mock` (bool)

### `Report`
- `id` (str, PK, e.g. `RPT-001`)
- `drain_id` (str, FK → `Drain.id` | null if candidate new drain)
- `photo_path` (str | null)
- `lat` (float), `lon` (float)
- `exif_lat` (float | null), `exif_lon` (float | null)
- `note` (str | null)
- `severity` (float 0–100)
- `blockage_type` (str)
- `confidence` (float 0–1)
- `reason` (str)
- `raw_ai_output` (JSON str)
- `needs_review` (bool)
- `created_at` (datetime)

### `CleanupJob`
- `id` (str, PK)
- `drain_id` (str, FK → `Drain.id`)
- `crew_name` (str | null)
- `status` (enum: `scheduled` | `in_progress` | `completed`)
- `before_report_id` (str | null)
- `after_report_id` (str | null)
- `verified` (bool)
- `created_at` (datetime), `completed_at` (datetime | null)

### `Crew`
- `id` (str, PK)
- `name` (str)
- `active` (bool)

### `RainfallSnapshot`
- `id` (int, PK)
- `lat` (float), `lon` (float)
- `source` (str)
- `total_24h_mm` (float), `total_72h_mm` (float)
- `hourly_json` (JSON str)
- `fetched_at` (datetime)

### `ImpactSummary` (computed view)
- `drains_cleared` (int)
- `homes_protected_estimate` (int)
- `waste_removed_kg_estimate` (float)
- `assumptions` (dict)
