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
| Fashoro Street, reported in Surulere | No | [PREMIUM TIMES event report](https://www.premiumtimesng.com/regional/ssouth-west/891405-heavy-rainfall-floods-lagos-communities-disrupts-airport-operations.html) | The provisional AOI is around Bode Thomas and does not include this reported area. OSM geocodes “Bishop Fashoro Street” to Jibowu/Mushin at approximately 6.5184 N, 3.3621 E, about 3.4 km from the AOI center and 2.85 km from its nearest boundary ([OSM Nominatim result](https://nominatim.openstreetmap.org/search?street=Fashoro%20Street&city=Lagos&country=Nigeria&format=jsonv2&limit=5)). The street name/administrative-area discrepancy must be checked before using it as a spatial match. |
| Other areas listed in the report | No | [PREMIUM TIMES event report](https://www.premiumtimesng.com/regional/ssouth-west/891405-heavy-rainfall-floods-lagos-communities-disrupts-airport-operations.html) | The article does not place these locations inside the Bode Thomas AOI. Do not count them as matches. |

**Overlap decision:** No event location is verified inside the provisional Bode Thomas AOI. The OSM/Nominatim result for Fashoro Street is approximate, conflicts with the report's Surulere label, and lies outside the AOI. A separate [29 June Pulse article](https://www.pulse.ng/story/flood-prone-areas-lagos-2026062915320028737) names Bode Thomas as a flood-prone road but does not identify a specific flooded segment or tie it to the 28 June event; it is qualitative context, not a geocoded event observation. Do not count either item as an in-AOI match.

## Backtest Method

The comparison unit is a uniquely reported event location with a source-backed,
verified point inside the committed AOI. Approximate geocodes,
regional mentions, and locations without a segment or coordinates are excluded.
Rank the exported `zones.geojson` polygons by their static `risk` field descending,
with zone ID ascending as the tie-break; use **K=1**. The metric is the fraction
of eligible event locations intersecting the top-1 zone. The random baseline is
the exact expected fraction when one zone is selected uniformly from all exported
zones. With zero eligible event locations, both rates are **not estimable**, not
zero. The script also reports an explicitly separate outside-AOI diagnostic; it
must not be interpreted as a backtest or model skill.

This method was fixed before calculating spatial overlap in this run. The zone
risk values themselves had already been generated and inspected for GEO-05, so
this is an exploratory retrospective comparison, not a preregistered evaluation.

## Result

Run `python validation/run_backtest.py` after generating `data/processed/zones.geojson`.
The current result is **not estimable**: there are zero verified event locations
inside the AOI, so top-1 overlap and the random-zone baseline are both N/A.
The approximate Fashoro Street geocode is 2,852 m from the AOI; it is outside
all four exported zones. For that excluded point only, the top-1 diagnostic is
0/1 and the exact random-zone diagnostic is 0/1 (0 of 4 zones intersect it).
This tie is forced by the AOI mismatch and says nothing about risk-ranking
performance.

The reproducible outputs are `validation/backtest_figure.svg` and
`validation/backtest_results.json`. The figure and Slide 6 in the pitch draft
show this no-go result and its limitations; do not describe it as evidence that
DrainWatch's ranking is consistent with the event or as statistical accuracy.

## DATA-01 photo-label audit

The metadata-only copy of Jabarii's DATA-01 package is in `validation/data01/`.
It inventories **15 photos**, below the original 30-photo target; the raw images
are excluded from Git per the source instructions and repository policy. The
package has 14 user-supplied photos and one attributed Wikimedia reference.

The labels contain **0/15** completed consensus rows. Both independent reviewer
worksheets and the reconciliation sheet have **0** completed rows, so human
agreement, model accuracy, and image-rejection rates are **not estimable**. The
existing `eval/run_eval.py` run loaded 15 rows but confirmed that it is still a
TODO stub; it does not call a vision provider or compute metrics. No image
inference was run or presented as a baseline.

Only PHOTO-015 has embedded GPS. It is an Onitsha camera location, not a
surveyed drain, and is outside the Bode Thomas AOI. It is not a 28 June 2026
flood observation and cannot be counted in the historical backtest. The
backtest remains not estimable because there are no verified in-AOI event
locations.
