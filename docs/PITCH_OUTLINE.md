# Pitch Deck Outline (Green Shift Hacks)

The slide text is in [DEMO_DECK_DRAFT.md](pitch/DEMO_DECK_DRAFT.md), with a
[presentable HTML slideshow](pitch/DEMO_DECK_DRAFT.html).

1. **Title & Hook:** DrainWatch AI — Clear the right drains *before* the rain hits.
2. **The Problem:** Urban flooding in Lagos driven by plastic/sachet-choked drains, reactive cleanup, and no prioritisation or proof.
3. **Why Not Just a Classifier?** A severe blockage is not automatically the highest priority; downstream exposure and rainfall add context to the decision. We combine **Vision Severity × Terrain Criticality × Rainfall Forecast**.
4. **How It Works (Architecture):** Photo + GPS → AI Severity → Catchment Criticality → Risk Index → Crew Route Optimiser.
5. **Live Demo / Screenshots:** Report flow, Risk Map, Crew Planner ("3 crews, 8 hours"), What-If Rainfall Simulator.
6. **Validation (Backtest):** Planned comparison of top-risk zones against a documented Lagos flood event and a random baseline. Present only after the method and result are complete; frame any overlap as *"consistent with"*, not accuracy.
7. **Honest Limits:** Heuristic index (not hydraulic modelling), 30 m DEM over flat terrain (neighbourhood scale), estimated waste/homes metrics.
8. **Business Model & Impact:** State drainage agencies (e.g. LAWMA/Ministry of Environment), flood insurers, estate managers, climate funds.
9. **Roadmap (No-Code Future):** WhatsApp + Pidgin reporting, waste-picker/recycler marketplace paying per kg, multi-city scaling.

## Deck branding

- Use the shared [DrainWatch AI mark](../frontend/public/drainwatch-mark.svg) on the title and closing slides; use it as the app favicon too.
- Keep the base palette consistent: deep teal `#0F766E`, slate `#0F172A`, and amber `#F2B84B`.
- Use the app's color-blind-safe risk palette in risk charts and legends: critical plum `#8F426F`, high orange `#8A4B00`, moderate blue `#005B96`, and low green-teal `#006B50`. Always include the written risk label with color.
