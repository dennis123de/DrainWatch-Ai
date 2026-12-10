"""SQLite database setup and session dependency."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def _make_engine():
    settings = get_settings()
    connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
    return create_engine(settings.DATABASE_URL, connect_args=connect_args)


engine = _make_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _ensure_sqlite_columns() -> None:
    """Add new optional columns to existing local SQLite tables safely."""
    if not str(engine.url).startswith("sqlite"):
        return
    extra_report_cols = {
        "image_sha256": "VARCHAR(64)",
        "image_dhash": "VARCHAR(16)",
        "reporter_key": "VARCHAR(64)",
        "duplicate_of_report_id": "VARCHAR(32)",
        "is_duplicate": "BOOLEAN DEFAULT 0",
        "suspicious": "BOOLEAN DEFAULT 0",
        "spam_flags": "TEXT DEFAULT '[]'",
    }
    with engine.begin() as conn:
        existing = {
            row[1] for row in conn.execute(text("PRAGMA table_info(reports)")).fetchall()
        }
        for col, col_type in extra_report_cols.items():
            if col not in existing:
                conn.execute(text(f"ALTER TABLE reports ADD COLUMN {col} {col_type}"))


def init_db() -> None:
    """Create all tables if they do not exist."""
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
