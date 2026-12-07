#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
rm -f "$ROOT_DIR/drainwatch.db" "$ROOT_DIR/backend/drainwatch.db"
cd "$ROOT_DIR/backend"
python -c "from app.db import init_db, SessionLocal; from app.seed.seed import seed_database; init_db(); db = SessionLocal(); print(f'Reset & seeded {seed_database(db, force=True)} drains.'); db.close()"
