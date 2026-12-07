# Risk Model & Heuristic Assumptions

> [!IMPORTANT]
> DrainWatch AI's risk index is a **relative prioritisation heuristic**, **not** hydraulic or hydrodynamic flood modelling. All weights and assumptions are configurable in `backend/app/config.py`.

## Flood-Risk Index Formula

Let:
- $s = \text{severity} / 100 \in [0, 1]$ (from AI vision scoring; `0` if unblocked)
- $c = \text{criticality} \in [0, 1]$ (downstream low-lying homes exposed, normalised within the AOI)
- $r = \text{clamp}(\text{forecast\_24h\_mm} / \text{RAIN\_REF\_MM}, 0, 1)$ (default `RAIN_REF_MM = 50.0`)

$$\text{risk} = 100 \times s \times (0.25 + 0.75 \cdot c) \times (0.30 + 0.70 \cdot r)$$

- An unblocked drain ($s = 0$) always scores `0`.
- Criticality and forecast rainfall scale the risk up.
- Every drain response includes `risk_breakdown: {severity: s, criticality: c, rainfall: r}` so the UI can explain *"why this drain is ranked here"*.

## Cleanup Duration & Crew Optimiser (Heuristic)

- **Estimated cleanup duration:** `30 min + 90 min * s` (configurable via `CLEANUP_BASE_MIN`, `CLEANUP_SEVERITY_MIN`).
- **Travel speed:** `15 km/h` placeholder (`TRAVEL_SPEED_KMH`), using Haversine distance between drains.
- **Optimiser objective:** Greedy selection by `value / total_time_min`, where:
  $$\text{value} = \text{homes\_exposed} \times s \times (0.30 + 0.70 \cdot r)$$
  subject to each crew's `hours * 60` minute budget, with nearest-neighbour ordering from the crew's current position.

## Waste Removed (Estimate)

- `waste_removed_kg_estimate = s * DRAIN_VOLUME_ASSUMPTION_KG` (default `75.0` kg per fully blocked drain).
- Assumptions are returned explicitly in `/api/impact`.
