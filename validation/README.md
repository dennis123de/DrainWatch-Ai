# Historical Flood Backtest (`validation/`)

> [!IMPORTANT]
> The backtest checks whether DrainWatch AI's heuristic risk ranking is **consistent with** a documented Lagos flood event compared to a random baseline. It does **not** measure statistical prediction accuracy.

## Documented Event (PLACEHOLDER — populate in DATA-02)
- **Date:** PLACEHOLDER (e.g., July 2024 / October 2024 Lagos flood event)
- **Rainfall:** PLACEHOLDER mm (cite NIMET / Open-Meteo / news report)
- **Affected areas inside/near AOI:**

| Area / Street | Inside AOI? | Evidence / Citation | Notes |
| --- | --- | --- | --- |
| PLACEHOLDER | TBD | PLACEHOLDER URL | Populate in DATA-02 |

## Backtest Method (populate in VAL-01 before running)
1. Freeze the method and top-K zone threshold before inspecting results.
2. Compare top-risk zones from DrainWatch AI against documented flooded areas.
3. Compare overlap against a random-zone baseline.
4. Record limitations honestly in `docs/LIMITATIONS.md`.
