# Contributing to DrainWatch AI

We are a small team running a **3-day hackathon sprint** (Green Shift Hacks):
- **Day 1 & Day 2:** Build days. **Feature freeze at the end of Day 2.**
- **Day 3:** Testing, polish, backup video, and submission only. **No new features on Day 3.**

## Working Agreements

1. **Two 15-minute syncs per day:** morning alignment and evening integration check. Use the morning sync to choose the day's issue-sized tasks; use the evening sync to surface blockers and confirm what is ready to merge.
2. **Branch naming:** `feat/<issue-number>-short-slug` or `fix/<issue-number>-short-slug` (e.g. `feat/14-risk-engine`, `fix/31-popup-overflow`).
3. **Conventional commits:** `feat:`, `fix:`, `docs:`, `chore:`, `test:`, `refactor:`.
4. **Small PRs, fast reviews:** Keep each PR focused on one issue and link that issue in the PR description. Request review as soon as the change is ready; aim for one teammate's review by the next sync. Merge through a PR after CI passes (`backend`, `geo`, `frontend`) and one teammate approves. Do not push directly to `main`.
5. **Feature freeze:** Finish planned features by the end of Day 2. Day 3 is for testing, bug fixes, demo polish, and submission. After the `v0.1-demo` release tag, merge only fixes linked to issues labeled `type:bug`.
6. **Definition of Done:**
   - Code runs locally and passes CI (`make lint && make test`).
   - Mock/fallback behaviour still works when `DEMO_MODE=mock`.
   - Risk scores and impact numbers are clearly labelled as **heuristic estimates**.
   - All acceptance criteria for the linked issue are met; docs are updated if API or model assumptions changed.
   - UI changes are checked at 360px mobile width and projector size.
7. **Never commit secrets or large files:**
   - Put secrets in `.env` (gitignored), never in code or `.env.example`.
   - Never commit rasters (`.tif`), large GeoPackages, model weights, or raw photo sets. Put download instructions in `data/README.md`.

## Optional GitHub Project board

Use a GitHub Project board only when the team has the required Projects permission. Keep GitHub issues as the source of truth; if a board is available, use `Backlog`, `Ready`, `In Progress`, `Review`, and `Done` to mirror issue status.

## Local Setup & Commands

```bash
cp .env.example .env
make install
make dev       # starts backend (:8000) and frontend (:5173)
make lint      # ruff (backend + geo) + eslint (frontend)
make test      # pytest (backend + geo) + vite build (frontend)
```
