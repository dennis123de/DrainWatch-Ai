# DrainWatch AI

**DrainWatch AI tells city teams which blocked drains to clear first, by combining what a blockage looks like, how many homes sit downstream, and the rain forecast, so cleanup happens before the flood, not after.**

![DrainWatch AI brand mark](frontend/public/drainwatch-mark.svg)

Brand palette: deep teal `#0F766E`, slate `#0F172A`, and amber `#F2B84B`. Risk colors are critical plum `#8F426F`, high orange `#8A4B00`, moderate blue `#005B96`, and low green-teal `#006B50`; the interface always shows the category text too.

> [!NOTE]
> Built for **Green Shift Hacks**. All risk scores, homes-protected counts, and waste-removed figures are **heuristic estimates** for prioritisation, not hydraulic modelling.

![DrainWatch AI Risk Map](docs/pitch/screenshot-map.png)

*Pitch deck:* [DrainWatch-AI-Pitch-Deck.pdf](docs/pitch/DrainWatch-AI-Pitch-Deck.pdf) · [Interactive HTML Deck](docs/pitch/DEMO_DECK_DRAFT.html) · *Demo walkthrough:* [3-Minute Demo Script](docs/DEMO_SCRIPT.md)

## How It Works

1. **See:** A citizen or field worker photographs a drain; AI estimates blockage severity (0–100) and type (`plastic`, `sediment`, `mixed`, `vegetation`, `none`).
2. **Understand:** Geospatial terrain analysis maps the drain to its catchment and counts downstream, low-lying buildings (**criticality**).
3. **Predict:** Severity + criticality + 24h rainfall forecast combine into a **flood-risk index** (0–100) per drain and per zone.
4. **Decide:** Given `N` crews and `H` hours, a greedy route optimiser recommends which drains to clear and in what order to protect the most homes.
5. **Simulate & Verify:** A what-if rainfall slider shows zone risk with vs. without cleanup, before/after photo verification confirms cleared drains (`STR-01`), perceptual `dhash` + GPS consistency checks flag duplicate/spam reports (`STR-02`), and teams can download a PDF cleanup report or use the mobile crew work-order checklist (`STR-03`).

## Quickstart

**Prerequisites:** Python 3.11+, Node.js 18+, npm.

```bash
git clone https://github.com/dennis123de/DrainWatch-Ai.git
cd DrainWatch-Ai
cp .env.example .env
make install
make dev
```

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000 (Swagger/OpenAPI at http://localhost:8000/docs)
- **Geo CLI:** `make geo-help`

By default `.env.example` runs with `DEMO_MODE=mock` and `VISION_PROVIDER=mock` so the entire app works offline with seeded sample data from `data/sample/`.
For `DEMO_MODE` values other than `mock`, generate the real AOI files
`data/processed/drains.geojson` and `data/processed/zones.geojson` before starting
the backend. The backend deliberately fails rather than falling back to sample
GeoJSON when either required real layer is missing.

### Windows PowerShell (without `make`)

Install Python 3.11+, Node.js 18+, and npm, then run these commands from the repository root:

```powershell
Copy-Item .env.example .env
python -m pip install -e "./backend[dev]"
python -m pip install -e "./geo[dev,spatial]"
npm --prefix frontend install
python -m pip install pre-commit
pre-commit install
```

The `spatial` extra installs Rasterio and the geospatial dependencies used by the `geo/` tools.
To start the app, run the backend and frontend in separate terminals:

```powershell
Set-Location backend
python -m uvicorn app.main:app --reload --port 8000
```

```powershell
Set-Location frontend
npm run dev
```

Run the checks from the repository root:

```powershell
python -m pytest -q -c backend/pyproject.toml backend/tests
python -m ruff check backend
python -m pytest -q -c geo/pyproject.toml geo/tests
python -m ruff check geo
npm --prefix frontend run lint
npm --prefix frontend run build
```

## Repository Map

| Path | Purpose |
| --- | --- |
| [`backend/`](backend/) | FastAPI service, SQLite models, vision provider interface, risk engine, crew optimiser |
| [`frontend/`](frontend/) | Mobile-first React + Vite + TypeScript + Tailwind + Leaflet web app |
| [`geo/`](geo/) | Python CLI (`drainwatch_geo`) for DEM, buildings, flow accumulation, and criticality |
| [`data/`](data/) | Download instructions (`data/README.md`) and small mock files in `data/sample/` |
| [`eval/`](eval/) | Vision severity evaluation script and `labels.csv` |
| [`validation/`](validation/) | Historical flood backtest scripts and notes |
| [`scripts/`](scripts/) | GitHub issue automation (`create_issues.py`), demo seed/reset helpers |
| [`docs/`](docs/) | Architecture, API contract, risk model, data sources, limitations, pitch & runbook |

## Documentation

- [Project Brief](docs/PROJECT_BRIEF.md)
- [Architecture](docs/ARCHITECTURE.md)
- [API Contract](docs/API_CONTRACT.md)
- [Data Model](docs/DATA_MODEL.md)
- [Risk Model](docs/RISK_MODEL.md)
- [Gemini Vision Setup and Rubric](docs/VISION.md)
- [Data Sources](docs/DATA_SOURCES.md)
- [Photo and Location Privacy](docs/PRIVACY.md)
- [Honest Limitations](docs/LIMITATIONS.md)
- [Demo Script](docs/DEMO_SCRIPT.md) · [Pitch Outline](docs/PITCH_OUTLINE.md) · [Judge Q&A](docs/JUDGE_QA.md) · [Runbook](docs/RUNBOOK.md)
- [Contributing and working agreements](CONTRIBUTING.md)
- [Release freeze and bug triage](docs/RELEASE.md)
- [Cross-device QA checklist](docs/QA_CHECKLIST.md)

## Honest Limits

- **Heuristic index, not hydraulic simulation:** The risk score is a relative prioritisation index, not a 2D hydrodynamic flood model.
- **Coarse terrain data:** Free elevation data (~30 m SRTM/Copernicus) over very flat Lagos terrain is reliable at **neighbourhood scale only**.
- **Backtest framing:** Historical flood comparison checks consistency with a documented flood event against a baseline, not statistical accuracy.
- **Incomplete drain maps:** Open data rarely maps urban micro-drains; field seeding is required for the target AOI.
- **Estimated impact:** Waste removed (kg) and homes protected are heuristic estimates based on configurable assumptions.

## Team

- `@dennis123de` — Backend, Geo & Deployment (`role:backend`, `role:geo`)
- `@Jabarii-dev` — AI Vision, Report Flow & QA (`role:ai`, `role:backend`)
- `@Anorak100` — Frontend UI, Field Research & Pitch (`role:frontend`, `role:product`)

## License

[MIT](LICENSE)
