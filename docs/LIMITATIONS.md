# Honest Limitations

We state these clearly in the documentation, UI, and pitch:

1. **Heuristic Risk Index, Not Hydraulic Modelling:** The risk score (`0–100`) is a relative prioritisation index combining AI blockage severity, downstream building count, and forecast rainfall. It does **not** simulate pipe capacity, overland flow depth, or tidal backwater.
2. **Coarse Elevation Data on Flat Terrain:** The AOI DEM is SRTM-derived with nominal ~30 m source resolution; its ~19 m output pixels are resampled, not additional terrain detail. D8 flow directions, stream cells, and catchments remain provisional until checked against imagery and verified drainage assets. They must not be presented as validated hydrological boundaries or used to claim flood depths.
3. **Backtest Framing:** Comparing top-risk zones against a documented flood event checks **consistency with** observed flooding relative to a random baseline—not statistical prediction accuracy.
4. **Incomplete Open Drain Data:** OpenStreetMap lacks most urban street-level drains and culverts; local field seeding is required for each AOI.
5. **Estimated Impact Numbers:** `homes_protected_estimate` and `waste_removed_kg_estimate` are heuristic estimates derived from configurable assumptions, not measured tonnage or insurance claims.
6. **Vision Scoring Limits:** Single-frame photos can be fooled by shadows, glare, or submerged grates; low-confidence or poor-quality images are flagged `needs_review`.
7. **Flow QA and Drainage Evidence:** On the current Bode Thomas AOI, the D8 QA overlay crosses dense building footprints without independently verified channels, so D8 is a no-go for hydrological claims. The fallback `exposure-proxy` uses OSM-mapped waterways and relative DEM elevation; its 250 m distance and 2 m elevation thresholds are estimates, not flood extents or hydraulic modelling. Imagery vintages vary and cannot confirm buried drains, flow capacity, or current conditions. OSM channels are not verified drains, and a local field survey is still required.
