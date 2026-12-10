# DrainWatch AI — Pitch Deck (`DEMO-03`)

**Status:** Finalised repository deck with live app screenshots, checked sample-dataset
planner metrics, business model, and roadmap. Exported PDF:
[DrainWatch-AI-Pitch-Deck.pdf](DrainWatch-AI-Pitch-Deck.pdf) · Interactive HTML:
[DEMO_DECK_DRAFT.html](DEMO_DECK_DRAFT.html).

**Branding:** Use the [DrainWatch AI mark](../../frontend/public/drainwatch-mark.svg),
deep teal `#0F766E`, slate `#0F172A`, and amber `#F2B84B`. Keep written labels
beside risk colors. Follow [the pitch outline](../PITCH_OUTLINE.md).

---

## Slide 1 — Clear the right drains before the rain

**On slide**

> DrainWatch AI helps city teams decide which blocked drains to clear first.

Photo reports + estimated exposure + rainfall forecast → ranked cleanup plan

**Visual:** Shared brand mark over a full-width Surulere street or drain photo
that the team has permission to use. Add Green Shift Hacks and team names.

**Speaker note:** Introduce this as a field decision-support demo for one
Surulere study area, not a citywide flood prediction system.

---

## Slide 2 — The problem: crews lack a ranked work list

**On slide**

- Blocked drains are reported, but teams need to know which ones matter most.
- A blockage score alone does not show downstream exposure or approaching rain.
- Crews need a shared, explainable order of work.

**Visual:** Three simple icons: report, map, crew. Avoid unsupported citywide
flooding statistics.

**Speaker note:** Frame the gap as a prioritisation problem. Do not imply that
DrainWatch replaces drainage inspections or flood warning systems.

---

## Slide 3 — Why not just a photo classifier?

**On slide**

> A severe blockage is not automatically the highest-priority drain.

- **Severity:** estimated from a drain photo.
- **Exposure:** estimated from mapped buildings and terrain.
- **Rainfall:** forecast input that changes the relative risk score.

The result is a **0–100 relative prioritisation index**, not a flood-depth
prediction.

**Visual:** Show the three inputs joining into a ranked drain card. Use category
names with colors, not color alone.

**Speaker note:** Explain that location and rainfall add operational context
that an image classifier cannot provide. The current score is heuristic.

---

## Slide 4 — From a field report to a crew plan

**On slide**

1. Photograph a drain and submit its location.
2. Review estimated severity, blockage type, and explanation.
3. See drains ranked on the map with their risk factors.
4. Generate a crew route and explore a rainfall scenario.

**Visual:** Four screenshots from the running app:
- [Mobile report](screenshot-report-mobile.png)
- [Risk map](screenshot-map.png)
- [Crew plan & verification](screenshot-plan.png)
- [What-if simulator](screenshot-simulate.png)

**Speaker note:** The report scorer can use the deterministic demo fallback.
Describe fallback results as sample/demo output when that mode is active.

---

## Slide 5 — Live demo: report → map → plan → simulator

**On slide**

- Open the report form from its QR code and submit a safe sample photo.
- Show the result and updated drain priority on the map.
- Set **3 crews** and **8 hours** in the crew planner.
- Change rainfall and compare the simulator with and without cleanup.

**Visual:** [Risk map](screenshot-map.png) and [Crew planner](screenshot-plan.png) from the current build.

**Speaker note:** All homes-protected and risk-change figures shown by the demo
are estimates. Keep the offline fallback ready.

---

## Slide 6 — Validation: event coverage is not estimable

**On slide**

- **0 verified event locations** inside the provisional Bode Thomas AOI.
- Top-1 overlap: **N/A**; random-zone baseline: **N/A** (no eligible events).
- An approximate Fashoro Street geocode is **2.85 km outside** the AOI and
  conflicts with the report's Surulere label.
- The outside-AOI diagnostic is **0/1 vs. 0/1** for top-1 and random zone; this
  is an area-coverage mismatch, not evidence for or against the ranking.

**Visual:** [Exploratory event-coverage figure](../../validation/backtest_figure.svg).
The result is a no-go for a quantitative in-AOI backtest, not a positive
consistency finding.

**Speaker note:** The Premium Times report is regional context; no source-backed
event point is verified inside the AOI. A separate Pulse report calls Bode
Thomas flood-prone but does not locate a specific segment or tie it to the
28 June event. This comparison is exploratory because zone risks were already
inspected during GEO-05. Do not claim consistency or statistical prediction
accuracy. See [validation notes](../../validation/README.md).

---

## Slide 7 — Operational impact: make limited crew time count

**On slide**

- Turn reports into an ordered list for a chosen number of crews and hours.
- Show estimated risk reduction and homes protected as decision-support
  indicators.
- Keep assumptions visible so teams can challenge the estimates.

**Checked sample-dataset planner metrics (3 crews, 8 hours):**
- `~769 homes protected` (heuristic exposure estimate across 7 assigned stops)
- `362.4` cumulative drain risk reduction
- Explicit assumptions: `15.0 km/h` travel speed, `30 min` base + up to `90 min` severity cleanup time

**Speaker note:** The prototype supports prioritisation; it does not prove that
a specific number of homes was protected or waste removed.

---

## Slide 8 — Honest limits

**On slide**

- Relative heuristic index, **not** hydraulic or flood-depth modelling.
- Coarse ~30 m elevation data over very flat terrain; neighbourhood-scale
  interpretation only.
- Drain and building coverage is incomplete; the current study area and
  exposure estimates remain provisional.
- Photo scoring can be affected by image quality; low-confidence cases need
  field review.

**Visual:** Four concise caveat cards with simple icons. Keep the text readable.

**Speaker note:** State that the provisional Bode Thomas boundary is not a
validated watershed. Refer to [limitations and assumptions](../LIMITATIONS.md).

---

## Slide 9 — Who could use it, and what comes next?

**On slide**

- **Potential users:** city drainage teams and estate managers; insurers and
  climate funders are possible partners to validate.
- **Next steps:** validate the study area and exposure data, complete field QA,
  and test the workflow with crews.
- **Roadmap:** WhatsApp/Pidgin reporting, recycler coordination, and expansion
  to other catchments—after field validation.

**Visual:** A simple “prototype → field pilot → more catchments” timeline. Mark
roadmap items as future work.

**Speaker note:** Avoid presenting buyers, partnerships, or roadmap items as
already secured or built. Close with the decision-support value: clear the
right drains before the rain.
