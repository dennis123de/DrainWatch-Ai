# Historical Flood Backtest (`validation/`)

> [!IMPORTANT]
> The backtest checks whether DrainWatch AI's heuristic risk ranking is **consistent with** a documented Lagos flood event compared to a random baseline. It does **not** measure statistical prediction accuracy.

## Documented Event

- **Event date:** Sunday, 28 June 2026. PREMIUM TIMES reported flooding after Sunday's heavy rainfall in a report published the following day.
- **Rainfall:** Open-Meteo's historical archive returns **11.5 mm** for 28 June and **24.5 mm** for 29 June at its returned grid cell (6.5026 N, 3.3221 E) for the query centered on the Surulere study area. These are gridded reanalysis estimates, not rain-gauge observations at the affected street; they are contextual evidence only.
- **Primary report:** [PREMIUM TIMES, “Heavy rainfall floods Lagos communities, disrupts airport operations”](https://www.premiumtimesng.com/regional/ssouth-west/891405-heavy-rainfall-floods-lagos-communities-disrupts-airport-operations.html). The report names Fashoro Street in Surulere among the worst-hit areas, along with Oshodi, Opeki Road, Abesan Estate, Ilupeju Road, Mushin, Akowonjo Road, Gbagada Expressway, and Idi-Oro.
- **Rainfall data:** [Open-Meteo Archive API query](https://archive-api.open-meteo.com/v1/archive?latitude=6.4965&longitude=3.3545&start_date=2026-06-28&end_date=2026-06-29&daily=precipitation_sum&timezone=Africa%2FLagos). The API snapped the request to 6.5026 N, 3.3221 E; do not describe the returned value as a local gauge measurement.

### Affected areas relative to the provisional AOI

| Area / Street | Inside AOI? | Evidence / Citation | Notes |
| --- | --- | --- | --- |
| Fashoro Street, reported in Surulere | No | [PREMIUM TIMES event report](https://www.premiumtimesng.com/regional/ssouth-west/891405-heavy-rainfall-floods-lagos-communities-disrupts-airport-operations.html) | The provisional AOI is around Bode Thomas and does not include this reported area. OSM geocodes “Bishop Fashoro Street” to Jibowu/Mushin at approximately 6.5184 N, 3.3621 E, about 3.4 km north of the AOI ([OSM Nominatim result](https://nominatim.openstreetmap.org/search?street=Fashoro%20Street&city=Lagos&country=Nigeria&format=jsonv2&limit=5)). The street name/administrative-area discrepancy must be checked before using it as a spatial match. |
| Other areas listed in the report | No | [PREMIUM TIMES event report](https://www.premiumtimesng.com/regional/ssouth-west/891405-heavy-rainfall-floods-lagos-communities-disrupts-airport-operations.html) | The article does not place these locations inside the Bode Thomas AOI. Do not count them as matches. |

**Overlap decision:** No reported affected street is verified inside the provisional Bode Thomas AOI. Fashoro/Surulere is a nearby alternative event area to investigate, not a confirmed match; verify its location and drainage connectivity before changing or expanding the AOI. The event is therefore documented as regional context, not evidence that the provisional catchment experienced flooding.

## Backtest Method (populate in VAL-01 before running)
1. Freeze the method and top-K zone threshold before inspecting results.
2. Compare top-risk zones from DrainWatch AI against documented flooded areas.
3. Compare overlap against a random-zone baseline.
4. Record limitations honestly in `docs/LIMITATIONS.md`.
