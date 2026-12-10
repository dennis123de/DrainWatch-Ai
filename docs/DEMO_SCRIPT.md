# 3-Minute Demo Script (PLACEHOLDER roles & fallback notes — finalise in DEMO-02)

For the cross-device report-to-simulator validation steps, use the [QA-01 checklist](QA_CHECKLIST.md).

For the offline backup recording, use the [DEMO-05 recording plan](pitch/BACKUP_VIDEO_RECORDING.md).

| Time | Speaker / Operator | Action & Talking Points | Fallback if Live Step Fails |
| --- | --- | --- | --- |
| **0:00 – 0:30** | Presenter | **Problem in one sentence:** Lagos drains choke on plastic and sediment, and cleanup happens *after* floods instead of before. DrainWatch AI tells crews which drains to clear first. | Slide deck |
| **0:30 – 1:00** | Judge / Field Op | **Live Report:** Judge scans the QR code, opens `/report`, uploads a drain photo (or uses a seeded test photo), and sees AI severity, blockage type, and reason in <5s. | Switch to `DEMO_MODE=mock` pre-cached photo |
| **1:00 – 1:30** | Operator | **Map Re-rank:** Switch to `/map`. Show the drain re-ranking and popup: *"This drain exposes ~N homes downstream; combined with forecast rain, risk is X/100."* | Use local cached `drains.geojson` |
| **1:30 – 2:00** | Operator | **Crew Optimiser:** Open `/plan`, enter **3 crews, 8 hours**, and show the ordered route per crew and estimated homes protected. | Pre-computed mock plan |
| **2:00 – 2:30** | Operator | **What-If Simulator:** Open `/simulate`, drag the rainfall slider up, and toggle **With Cleanup** vs **Without Cleanup** to show zone risk dropping. | Backup video / screenshots |
| **2:30 – 3:00** | Presenter | **Validation, Limits & Roadmap:** Show the historical flood backtest figure, state honest limits (heuristic index, 30 m DEM), and close with roadmap (WhatsApp + Pidgin, recycler marketplace). | Static slides |
