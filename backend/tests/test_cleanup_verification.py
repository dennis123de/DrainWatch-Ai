"""Tests for STR-01 before/after cleanup verification and STR-03 PDF cleanup report."""

from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api import cleanups
from app.config import get_settings
from app.db import Base, get_db
from app.main import app
from app.models import CleanupJob, Drain, Report
from app.services.rainfall import load_sample_rainfall
from app.services.vision.base import SeverityResult, VisionUnavailable


def _png_bytes(color=(30, 120, 60)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (48, 48), color).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def cleanup_api(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'cleanups.db'}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    with factory() as db:
        db.add(
            Drain(
                id="DRN-TEST",
                lat=6.5,
                lon=3.35,
                name="Test Drain",
                severity=85.0,
                blockage_type="plastic",
                confidence=0.92,
                homes_exposed=120,
                criticality=0.85,
                status="reported",
                mock=True,
            )
        )
        db.add(
            Report(
                id="RPT-BEFORE",
                drain_id="DRN-TEST",
                lat=6.5,
                lon=3.35,
                severity=85.0,
                blockage_type="plastic",
                confidence=0.92,
                reason="Initial blockage",
                raw_ai_output="{}",
                needs_review=False,
            )
        )
        db.commit()

    def dependency():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = dependency
    monkeypatch.setattr(cleanups, "fetch_rainfall", lambda *_args, **_kwargs: load_sample_rainfall())
    settings = get_settings().model_copy()
    monkeypatch.setattr(cleanups, "get_settings", lambda: settings)
    with TestClient(app) as client:
        yield client, factory, settings
    app.dependency_overrides.pop(get_db)
    engine.dispose()


def test_after_photo_verifies_clear_drain_and_drops_risk(cleanup_api, monkeypatch):
    client, factory, _ = cleanup_api

    class ClearScorer:
        def score(self, _raw):
            return SeverityResult(
                severity=0.0,
                blockage_type="none",
                confidence=0.94,
                reason="Grate is unobstructed after cleanup.",
                needs_review=False,
                raw={"provider": "mock"},
            )

    monkeypatch.setattr(cleanups, "get_vision_provider", lambda: ClearScorer())
    created = client.post("/api/cleanups", json={"drain_id": "DRN-TEST", "crew": "Crew 1"})
    assert created.status_code == 200
    job = created.json()
    assert job["before_report_id"] == "RPT-BEFORE"

    done = client.patch(
        f"/api/cleanups/{job['id']}/complete",
        files={"after_image": ("after.png", _png_bytes(), "image/png")},
    )
    assert done.status_code == 200
    body = done.json()
    assert body["status"] == "completed"
    assert body["verified"] is True
    assert body["needs_review"] is False
    assert body["after_severity"] == 0.0
    assert body["new_risk"] == 0.0
    assert body["after_report_id"] is not None

    with factory() as db:
        drain = db.get(Drain, "DRN-TEST")
        assert drain.status == "cleared"
        assert drain.severity == 0.0
        assert db.get(CleanupJob, job["id"]).verified is True


def test_low_confidence_after_photo_routes_to_needs_review(cleanup_api, monkeypatch):
    client, factory, _ = cleanup_api

    class BlurryScorer:
        def score(self, _raw):
            return SeverityResult(
                severity=0.0,
                blockage_type="none",
                confidence=0.42,
                reason="Image too dark to verify grate.",
                needs_review=True,
                raw={"provider": "mock"},
            )

    monkeypatch.setattr(cleanups, "get_vision_provider", lambda: BlurryScorer())
    job_id = client.post("/api/cleanups", json={"drain_id": "DRN-TEST", "crew": "Crew 1"}).json()["id"]

    res = client.patch(
        f"/api/cleanups/{job_id}/complete",
        files={"after_image": ("dark.png", _png_bytes((5, 5, 5)), "image/png")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "needs_review"
    assert body["verified"] is False
    assert body["needs_review"] is True
    assert body["new_risk"] > 0

    with factory() as db:
        drain = db.get(Drain, "DRN-TEST")
        assert drain.status == "unverified"
        assert drain.severity == 85.0


def test_still_blocked_after_photo_routes_to_needs_review(cleanup_api, monkeypatch):
    client, factory, _ = cleanup_api

    class StillBlockedScorer:
        def score(self, _raw):
            return SeverityResult(
                severity=72.0,
                blockage_type="plastic",
                confidence=0.91,
                reason="Plastic debris still blocking inlet.",
                needs_review=False,
                raw={"provider": "mock"},
            )

    monkeypatch.setattr(cleanups, "get_vision_provider", lambda: StillBlockedScorer())
    job_id = client.post("/api/cleanups", json={"drain_id": "DRN-TEST", "crew": "Crew 2"}).json()["id"]

    res = client.patch(
        f"/api/cleanups/{job_id}/complete",
        files={"after_image": ("blocked.png", _png_bytes((200, 50, 50)), "image/png")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "needs_review"
    assert body["verified"] is False
    assert body["needs_review"] is True
    assert body["new_risk"] > 0

    with factory() as db:
        assert db.get(Drain, "DRN-TEST").status == "unverified"


def test_after_photo_error_handling_and_pdf_report(cleanup_api, monkeypatch):
    client, _, _ = cleanup_api
    job_id = client.post("/api/cleanups", json={"drain_id": "DRN-TEST", "crew": "Crew 1"}).json()["id"]

    invalid = client.patch(
        f"/api/cleanups/{job_id}/complete",
        files={"after_image": ("bad.txt", b"not-an-image", "text/plain")},
    )
    assert invalid.status_code == 415

    class DownScorer:
        def score(self, _raw):
            raise VisionUnavailable("Vision down")

    monkeypatch.setattr(cleanups, "get_vision_provider", lambda: DownScorer())
    down = client.patch(
        f"/api/cleanups/{job_id}/complete",
        files={"after_image": ("after.png", _png_bytes(), "image/png")},
    )
    assert down.status_code == 503

    listed = client.get("/api/cleanups")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    pdf_res = client.get("/api/cleanups/report.pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-1.4")
    assert b"DrainWatch AI" in pdf_res.content
