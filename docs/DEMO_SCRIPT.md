# 3-Minute Demo Script (`DEMO-02`)

For the cross-device report-to-simulator validation steps, use the [QA-01 checklist](QA_CHECKLIST.md).
For the offline backup recording, use the [DEMO-05 recording plan](pitch/BACKUP_VIDEO_RECORDING.md).

## Team Roles

- **Presenter (problem, framing, validation, roadmap):** `@Anorak100`
- **Operator (live app walkthrough & transitions):** `@Jabarii-dev`
- **Field Op / Backup (QR phone scan, `reset-demo`, fallback toggle):** `@dennis123de`

> **Target runtime:** `2:45` live walkthrough (`~15s` buffer under the 3:00 limit).

| Time | Role | Action & Talking Points | Fallback if Live Step Fails |
| --- | --- | --- | --- |
| **0:00 – 0:25** | Presenter (`@Anorak100`) | **Problem & Hook:** Urban drains in Surulere/Lagos choke on plastic and sediment, and cleanup happens *after* floods instead of before. DrainWatch AI combines photo severity, downstream building exposure, and rain forecasts so crews clear the right drains first. | Slide 1–3 in [DEMO_DECK_DRAFT.html](pitch/DEMO_DECK_DRAFT.html) |
| **0:25 – 0:55** | Field Op (`@dennis123de`) + Operator (`@Jabarii-dev`) | **Live Report (`/report`):** Scan the QR code, upload a safe drain photo, and show AI severity, blockage type, duplicate/GPS consistency checks, and updated drain rank in `<5s`. | Switch to `DEMO_MODE=mock` / bundled offline fallback |
| **0:55 – 1:25** | Operator (`@Jabarii-dev`) | **Risk Map (`/map`):** Show the ranked drains and zone polygons, click the top drain popup: *"This drain exposes ~N homes downstream; combined with forecast rain, heuristic risk is X/100."* | Bundled `MOCK_DRAINS` / `MOCK_ZONES` auto-fallback |
| **1:25 – 2:00** | Operator (`@Jabarii-dev`) | **Crew Planner, Work-Order & Verification (`/plan`):** Enter **3 crews, 8 hours**, generate the ordered route, show the **Crew Work-Order Checklist**, verify a stop with an after-photo (`STR-01`, risk drops to `0`), and point to **Download PDF report** (`STR-03`). | Pre-computed mock crew plan + `window.print()` |
| **2:00 – 2:25** | Operator (`@Jabarii-dev`) | **What-If Simulator (`/simulate`):** Drag the rainfall slider up and toggle **With Cleanup** vs **Without Cleanup** to show heuristic zone risk dropping. | Client-side mock simulation curve / backup video |
| **2:25 – 2:45** | Presenter (`@Anorak100`) | **Validation, Honest Limits & Next Steps:** Explain the backtest coverage no-go honestly (heuristic index, ~30 m SRTM DEM, provisional OSM drain candidates, no hydraulic claim) and close with the pilot → WhatsApp/Pidgin → multi-catchment roadmap. | Slide 6–9 + offline 3-min video |
