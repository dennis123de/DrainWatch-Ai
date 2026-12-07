"""Tests for the SQLite sample seeding workflow."""

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import Crew, Drain
from app.seed.seed import seed_database


def test_seed_database_is_idempotent(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'seed.db'}")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    with session_factory() as db:
        seeded_count = seed_database(db)
        assert seeded_count > 0
        assert db.query(Drain).count() == seeded_count
        assert db.query(Crew).count() == 3
        assert seed_database(db) == 0

    engine.dispose()
