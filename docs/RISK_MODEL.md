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

## Provisional Per-Drain Criticality

The geo pipeline assigns a candidate to a D8-derived catchment only when its point is
inside that polygon. It samples the DEM at the drain point and at each building
footprint's representative point, then counts footprints in that same catchment whose
relative elevation (`building - drain`) is at most the configured threshold (default
`2 m`). These footprint counts populate `homes_exposed`; they are a proxy, not verified
household counts or proof that water flows from a particular drain to a building.
Catchments and OSM-derived drain candidates are provisional, and candidates outside
all catchments retain a null `catchment_id` and zero exposure rather than being
assigned by proximity.

Per-drain `criticality` is `homes_exposed / maximum homes_exposed` within the AOI,
or zero for every drain when no buildings qualify. The exported zone risk is the
mean normalized criticality of its assigned drains multiplied by 100. This static
zone value is a relative exposure heuristic; the API may recompute risk from drain
severity and rainfall. DEM resolution and flat terrain limit the usefulness of small
relative-elevation thresholds.

The sensitivity check for the current Bode Thomas data compares `1 m`, `2 m`, and
`3 m` thresholds using the same DEM and unsmoothed D8 polygons. Of 46 candidates,
16 fall inside a generated catchment. Across the four catchments, unique qualifying
building-footprint counts are `410`, `429`, and `436`, respectively; the fourth
catchment has no assigned candidate drain. The summed per-drain counts are larger
(`1,710`, `1,940`, and `2,112`) because multiple drains can share a catchment and
exposure. Threshold changes therefore affect the estimate; they do not establish
hydrological stability. No smoothing parameter is used in this method, and these
provisional catchment boundaries are consumed without smoothing.

## Cleanup Duration & Crew Optimiser (Heuristic)

- **Estimated cleanup duration:** `30 min + 90 min * s` (configurable via `CLEANUP_BASE_MIN`, `CLEANUP_SEVERITY_MIN`).
- **Travel speed:** `15 km/h` placeholder (`TRAVEL_SPEED_KMH`), using Haversine distance between drains.
- **Optimiser objective:** Greedy selection by `value / total_time_min`, where:
  $$\text{value} = \text{homes\_exposed} \times s \times (0.30 + 0.70 \cdot r)$$
  subject to each crew's `hours * 60` minute budget, with nearest-neighbour ordering from the crew's current position.
- **Deterministic ties:** Equal value-per-minute choices prefer the shorter travel time, then the lexicographically smaller drain ID. Candidates that do not fit the remaining time budget stay unscheduled.

## Waste Removed (Estimate)

- `waste_removed_kg_estimate = s * DRAIN_VOLUME_ASSUMPTION_KG` (default `75.0` kg per fully blocked drain).
- Assumptions are returned explicitly in `/api/impact`.
