# Demo Runbook & Failure Recovery

Quick recovery steps during live testing or judging (`QA-02`).

| Failure | Symptom | One-Step Recovery |
| --- | --- | --- |
| **No Wi-Fi / Internet down** | Open-Meteo or Vision API times out | Set `DEMO_MODE=mock` and `VISION_PROVIDER=mock` in `.env` and restart backend; frontend automatically falls back to `src/mock/` with a "demo data" badge. |
| **Vision API rate limit / error** | `POST /api/reports` slow or 502 | Switch `VISION_PROVIDER=mock` in `.env` (deterministic offline scorer). |
| **Corrupted / messy demo DB** | Too many test reports or cleared drains | Run `make reset-demo` (or `bash scripts/reset_demo.sh`) to wipe SQLite and re-seed sample data in <10 seconds. |
| **Backend unreachable from phone** | Frontend shows network error | Verify `CORS_ORIGINS` includes the frontend URL and `VITE_API_URL` points to the public backend URL. |
