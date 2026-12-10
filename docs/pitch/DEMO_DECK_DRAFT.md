# DrainWatch AI — First Pitch Deck Draft

**Status:** First-draft slide content for the shared presentation. Move these
slides into the team deck and replace the marked placeholders after the backtest
and demo screenshots are ready. Do not present placeholder values as results.

**Presentable browser deck:** [Open DEMO_DECK_DRAFT.html](DEMO_DECK_DRAFT.html).
The external shared presentation is not connected in this workspace.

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

**Visual:** Four screenshots from the actual app: report result, risk map, crew
planner, simulator. **Placeholder:** Capture current build screenshots.

**Speaker note:** The report scorer can use the deterministic demo fallback.
Describe fallback results as sample/demo output when that mode is active.

---

## Slide 5 — Live demo: report → map → plan → simulator

**On slide**

- Open the report form from its QR code and submit a safe sample photo.
- Show the result and updated drain priority on the map.
- Set **3 crews** and **8 hours** in the crew planner.
- Change rainfall and compare the simulator with and without cleanup.

**Visual:** One annotated screenshot or short screen recording of the flow.
**Placeholder:** Add screenshots after the cross-device QA run.

**Speaker note:** All homes-protected and risk-change figures shown by the demo
are estimates. Keep the offline fallback ready.

---

## Slide 6 — Validation: evidence and an open check

**On slide**

- A June 2026 report documents flooding in several Lagos areas.
- The reported affected streets have **not** been verified inside the
  provisional Bode Thomas study area.
- The historical backtest and random-baseline comparison are still pending.

**Visual placeholder:** Add the predeclared top-risk vs. random-baseline figure
only after issue #25 is complete. Until then, show a simple “Backtest pending”
status and the event-source map.

**Speaker note:** The event is regional context, not proof that the study area
flooded. If a valid spatial comparison is completed, say “consistent with” and
do not report statistical prediction accuracy. See [validation notes](../../validation/README.md).

---

## Slide 7 — Operational impact: make limited crew time count

**On slide**

- Turn reports into an ordered list for a chosen number of crews and hours.
- Show estimated risk reduction and homes protected as decision-support
  indicators.
- Keep assumptions visible so teams can challenge the estimates.

**Visual placeholder:** Capture the planner output and its assumptions from the
current build. Do not add a numeric headline until the displayed value and its
assumptions are checked for the demo dataset.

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
