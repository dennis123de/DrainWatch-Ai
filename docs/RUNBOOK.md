# Demo Runbook & Failure Recovery

Quick recovery steps during live testing or judging (`QA-02`).

## Free-Tier Deployment (Render + Vercel)

The repository includes a Render blueprint for the API (`render.yaml`) and a Vercel
configuration for the Vite frontend (`frontend/vercel.json`).

The Render blueprint runs in live mode and requires the committed
`data/processed/drains.geojson` and `data/processed/zones.geojson` outputs. They
contain provisional OSM-derived candidates and heuristic zones, not field-verified
inlets or validated watersheds. At startup, the API seeds these records into
SQLite; live-mode routes exclude any stale mock records left in that database.

1. Import the repository into Render as a Blueprint and create the `drainwatch-api`
   web service. Set `CORS_ORIGINS` to the frontend's Vercel origin (no trailing slash),
   then redeploy the API.
2. Import the repository into Vercel with the project root set to `frontend`. Set
   `VITE_API_URL` to the Render API origin (no trailing slash) and deploy. The report
   QR code uses the active frontend origin; set `VITE_PUBLIC_URL` to the canonical
   public frontend origin when you need QR links to use a specific deployed domain.
   The `/report` path is rewritten to the single-page app and opens the report form.
3. The Render API runs in live mode; use `DEMO_MODE=mock` only for local/offline
   recovery. `VISION_PROVIDER=mock` remains the default because the external vision
   provider is currently a stub; a key alone does not enable real vision scoring.

The free Render service may sleep when idle, so its first request can take longer.

The report upload endpoint allows 10 uploads per client IP per minute using
process-local memory; limits are not shared across multiple app instances.
Follow [Photo and Location Privacy](PRIVACY.md) when collecting field photos.

| Failure | Symptom | One-Step Recovery |
| --- | --- | --- |
| **No Wi-Fi / Internet down** | Open-Meteo or Vision API times out | Set `DEMO_MODE=mock` and `VISION_PROVIDER=mock` in `.env` and restart backend; frontend automatically falls back to `src/mock/` with a "demo data" badge. |
| **Vision API rate limit / error** | `POST /api/reports` or cleanup verify returns 502/503/504 | Switch `VISION_PROVIDER=mock` in `.env` (deterministic offline scorer) and retry; no partial DB write occurs on 503/504. |
| **Upload rate-limit hit** | `POST /api/reports` returns HTTP 429 | Wait `Retry-After` seconds (limit is 10 uploads/min per IP) or switch client network/reset process. |
| **Missing real geo outputs** | Backend fails at startup in `DEMO_MODE=live` | Run `drainwatch_geo` to generate `data/processed/drains.geojson` and `zones.geojson`, or switch `DEMO_MODE=mock` for offline recovery. |
| **Corrupted / messy demo DB** | Too many test reports or unverified cleanups | Run `make reset-demo` (or `bash scripts/reset_demo.sh`) to wipe SQLite and re-seed sample data (verified locally in ~3.1s). |
| **Backend unreachable from phone** | Frontend shows network error / demo badge | Verify `CORS_ORIGINS` includes the frontend URL and `VITE_API_URL` points to the public backend URL. |

## Verified Drill & Performance Snapshot (`QA-02`)

- **Reset drill (`scripts/reset_demo.sh`):** Wiped SQLite and re-seeded 8 mock drains in **3.10s** (`< 1 min` acceptance met).
- **Local API latency (mock/offline mode):** Verified in automated test & local smoke runs (`< 5s` report scoring, `< 3s` map drains/zones fetch). Note: live Gemini latency over mobile data depends on external network + Render cold-start wake-up.
