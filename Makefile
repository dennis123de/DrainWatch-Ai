.PHONY: install dev test lint seed reset-demo geo-help

PYTHON ?= python
PIP ?= $(PYTHON) -m pip

install:
	$(PIP) install -e "./backend[dev]"
	$(PIP) install -e "./geo[dev]"
	cd frontend && npm install

dev:
	@echo "Starting backend (port 8000) and frontend (port 5173)..."
	@npx concurrently --kill-others "cd backend && $(PYTHON) -m uvicorn app.main:app --reload --port 8000" "cd frontend && npm run dev" || \
		(echo "Run backend and frontend in two terminals if concurrently is unavailable:"; \
		 echo "  cd backend && uvicorn app.main:app --reload --port 8000"; \
		 echo "  cd frontend && npm run dev")

test:
	cd backend && $(PYTHON) -m pytest -q
	cd geo && $(PYTHON) -m pytest -q
	cd frontend && npm run build

lint:
	cd backend && $(PYTHON) -m ruff check .
	cd geo && $(PYTHON) -m ruff check .
	cd frontend && npm run lint

seed:
	cd backend && $(PYTHON) -m app.seed.seed

reset-demo:
	bash scripts/reset_demo.sh

geo-help:
	cd geo && $(PYTHON) -m drainwatch_geo.cli --help
