# Honest Limitations

We state these clearly in the documentation, UI, and pitch:

1. **Heuristic Risk Index, Not Hydraulic Modelling:** The risk score (`0–100`) is a relative prioritisation index combining AI blockage severity, downstream building count, and forecast rainfall. It does **not** simulate pipe capacity, overland flow depth, or tidal backwater.
2. **Coarse Elevation Data on Flat Terrain:** Free DEMs (SRTM / Copernicus GLO-30) have ~30 m horizontal resolution and vertical noise comparable to Lagos's gentle slopes. Catchment boundaries and `homes_exposed` are reliable at **neighbourhood scale only**. *(If `GEO-03` uses the distance-to-channel fallback, note that explicitly here.)*
3. **Backtest Framing:** Comparing top-risk zones against a documented flood event checks **consistency with** observed flooding relative to a random baseline—not statistical prediction accuracy.
4. **Incomplete Open Drain Data:** OpenStreetMap lacks most urban street-level drains and culverts; local field seeding is required for each AOI.
5. **Estimated Impact Numbers:** `homes_protected_estimate` and `waste_removed_kg_estimate` are heuristic estimates derived from configurable assumptions, not measured tonnage or insurance claims.
6. **Vision Scoring Limits:** Single-frame photos can be fooled by shadows, glare, or submerged grates; low-confidence or poor-quality images are flagged `needs_review`.
