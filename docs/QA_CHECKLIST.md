# QA-01: Cross-device demo checklist

This checklist covers the required report-to-simulator walkthrough on iPhone
Safari, Android Chrome, and a laptop browser under a throttled connection.
Record one run per device. Do not mark the acceptance criteria complete until
all three runs pass.

## Run setup

Use the same demo build and network profile for all three devices. Record the
build commit, test URL, browser version, and throttling profile with the results.
Use a staging or local demo deployment with seeded data; avoid test submissions
to a public judging deployment. Use a drain photo that is safe to share and
contains no faces, number plates, or private property.

| Device | Browser and version | Build commit | Test URL | Throttling profile | Tester / date | Result |
| --- | --- | --- | --- | --- | --- | --- |
| iPhone | Safari |  |  |  |  | Not run |
| Android | Chrome |  |  |  |  | Not run |
| Laptop | Record browser and version |  |  |  |  | Not run |

## Steps for each device

Record **Pass**, **Fail**, or **Blocked** for every step. Add a short note for
any failure and file it as a GitHub issue with the `type:bug` label.

| # | Action | Expected result | Result / notes |
| --- | --- | --- | --- |
| 1 | Open the demo URL, then open `/report` directly. On phone, scan the report QR code if available. | The report page loads without layout overflow; direct navigation and QR both reach the report form. |  |
| 2 | Select a permitted drain photo and submit the report. | A score result appears with blockage type and explanation, or the UI clearly identifies a demo fallback/error and offers recovery. |  |
| 3 | Open `/map` after submission. | The new report is reflected in the map or drain priority; the ranking and any estimates remain clearly identified as heuristic. |  |
| 4 | Open `/plan`, set 3 crews and 8 hours, and generate the plan. | Crew assignments and ordered route details render and remain usable at the tested viewport. |  |
| 5 | Open `/simulate`, change the rainfall amount, and compare with cleanup against without cleanup. | The displayed impact responds to the slider and toggle; estimates are labeled as heuristic. |  |
| 6 | Repeat the report submission or another core step after a timeout or temporary network interruption. | The UI remains responsive, communicates failure or fallback clearly, and provides a usable retry or recovery path. |  |

## Run summary

| Device | All steps pass? | Bug issue links | Notes |
| --- | --- | --- | --- |
| iPhone Safari |  |  |  |
| Android Chrome |  |  |  |
| Laptop browser |  |  |  |

QA-01 passes only when all three device summaries pass. A blocked run is not a
pass; record the missing device or environment and rerun before judging.
