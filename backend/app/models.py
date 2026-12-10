"""SQLAlchemy ORM models matching docs/DATA_MODEL.md."""

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class Drain(Base):
    __tablename__ = "drains"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    catchment_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    severity: Mapped[float | None] = mapped_column(Float, nullable=True)
    blockage_type: Mapped[str] = mapped_column(String(32), default="none")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    homes_exposed: Mapped[int] = mapped_column(Integer, default=0)
    criticality: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(32), default="reported")
    last_report_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    mock: Mapped[bool] = mapped_column(Boolean, default=True)

    reports: Mapped[list["Report"]] = relationship(back_populates="drain")
    cleanups: Mapped[list["CleanupJob"]] = relationship(back_populates="drain")


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    drain_id: Mapped[str | None] = mapped_column(ForeignKey("drains.id"), nullable=True)
    photo_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    exif_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    exif_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[float] = mapped_column(Float, nullable=False)
    blockage_type: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str] = mapped_column(Text, default="")
    raw_ai_output: Mapped[str] = mapped_column(Text, default="{}")
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    image_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    image_dhash: Mapped[str | None] = mapped_column(String(16), nullable=True)
    reporter_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    duplicate_of_report_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    suspicious: Mapped[bool] = mapped_column(Boolean, default=False)
    spam_flags: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    drain: Mapped["Drain | None"] = relationship(back_populates="reports")


class CleanupJob(Base):
    __tablename__ = "cleanup_jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    drain_id: Mapped[str] = mapped_column(ForeignKey("drains.id"), nullable=False)
    crew_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="scheduled")
    before_report_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    after_report_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    drain: Mapped["Drain"] = relationship(back_populates="cleanups")


class Crew(Base):
    __tablename__ = "crews"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class RainfallSnapshot(Base):
    __tablename__ = "rainfall_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    total_24h_mm: Mapped[float] = mapped_column(Float, nullable=False)
    total_72h_mm: Mapped[float] = mapped_column(Float, nullable=False)
    hourly_json: Mapped[str] = mapped_column(Text, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
