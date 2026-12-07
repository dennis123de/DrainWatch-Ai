# Project Brief — DrainWatch AI

**One-liner:** DrainWatch AI tells city teams which blocked drains to clear first, by combining what a blockage looks like, how many homes sit downstream, and the rain forecast, so cleanup happens before the flood, not after.

## Problem
Flooding in Lagos and similar cities is made worse by urban drains choked with plastic, nylon sachets, and sediment. Cleanup is reactive, teams lack a way to know which drain matters most, and there is no proof of completion.

## Solution Flow
1. **See:** A person photographs a drain; AI estimates blockage severity (0–100) and type.
2. **Understand:** The system maps the drain onto terrain and finds buildings downstream and low enough to flood (**criticality**).
3. **Predict:** Severity + criticality + rainfall forecast become a **flood-risk index** per drain and per zone.
4. **Decide:** Given `N` crews and `H` hours, an optimiser recommends which drains to clear and in what order to protect the most homes.
5. **Verify (Stretch):** An after-photo confirms the drain is clear.

## 3-Day Hackathon Schedule (Green Shift Hacks)
- **Day 1 & Day 2:** Build days. **Feature freeze at the end of Day 2.**
- **Day 3:** Testing, polish, backup video, and submission only. No new features on Day 3.

## Scope
- **Target AOI:** **One** Lagos catchment chosen on Day 1 (`GEO-01`). Deep and believable beats citywide and shallow.
- **Must-build:** Photo-to-severity, criticality score, risk index, crew optimiser, what-if rainfall simulator, live report flow, one historical backtest, demo, and pitch.
- **Stretch (only if ahead before Day 2 freeze):** Before/after verification, duplicate/spam detection, one extra channel (Telegram bot / crew work-order view / PDF cleanup report).
- **Roadmap (slides only, no code):** WhatsApp + Pidgin, recycler marketplace, multi-city scaling, business model.

## Honest Limits
- The risk index is a **relative heuristic**, not hydraulic modelling.
- Free elevation data is coarse (~30 m) and Lagos is very flat, so catchments are reliable at **neighbourhood scale only**.
- The backtest shows **consistency with** a documented flood, not statistical accuracy.
- Real drain networks are poorly mapped in open data.
- Waste-removed and homes-protected numbers are **estimates**.
