# Contributing to DrainWatch AI

We are a small team running a **3-day hackathon sprint** (Green Shift Hacks):
- **Day 1 & Day 2:** Build days. **Feature freeze at the end of Day 2.**
- **Day 3:** Testing, polish, backup video, and submission only. **No new features on Day 3.**

## Working Agreements

1. **Two short syncs per day** (morning alignment + evening integration check).
2. **Branch naming:** `feat/<issue-id>-short-slug` (e.g. `feat/be-03-risk-engine`, `fix/fe-01-popup-overflow`).
3. **Conventional commits:** `feat:`, `fix:`, `docs:`, `chore:`, `test:`, `refactor:`.
4. **Small PRs, fast reviews:** Keep PRs focused on one issue. CI must pass (`backend`, `geo`, `frontend`), and at least one teammate glances at the PR before merging.
5. **Definition of Done:**
   - Code runs locally and passes CI (`make lint && make test`).
   - Mock/fallback behaviour still works when `DEMO_MODE=mock`.
   - Risk scores and impact numbers are clearly labelled as **heuristic estimates**.
   - Docs updated if API or model assumptions changed.
6. **Never commit secrets or large files:**
   - Put secrets in `.env` (gitignored), never in code or `.env.example`.
   - Never commit rasters (`.tif`), large GeoPackages, model weights, or raw photo sets. Put download instructions in `data/README.md`.

## Local Setup & Commands

```bash
cp .env.example .env
make install
make dev       # starts backend (:8000) and frontend (:5173)
make lint      # ruff (backend + geo) + eslint (frontend)
make test      # pytest (backend + geo) + vite build (frontend)
```
