"""Tests for STR-02 duplicate image, GPS consistency, and reporter reputation checks."""

from io import BytesIO

import piexif
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api import reports
from app.config import get_settings
from app.db import Base, get_db
from app.main import app
from app.models import Drain, Report
from app.services import rate_limit
from app.services.rainfall import load_sample_rainfall
from app.services.vision.base import SeverityResult


def _textured_image(seed: int = 0, gps: dict | None = None) -> bytes:
    img = Image.new("RGB", (96, 96), (40 + seed * 10, 80, 110))
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, 45, 70], fill=(220, 180, 60))
    draw.line([0, 90 - seed * 5, 95, 10 + seed * 5], fill=(20, 220, 140), width=6)
    buf = BytesIO()
    kwargs = {"exif": piexif.dump({"GPS": gps})} if gps else {}
    img.save(buf, format="JPEG", **kwargs)
    return buf.getvalue()


def _gps(lat_deg: int = 6, lat_min: int = 30, lon_deg: int = 3, lon_min: int = 21) -> dict:
    return {
        piexif.GPSIFD.GPSLatitudeRef: b"N",
        piexif.GPSIFD.GPSLatitude: ((lat_deg, 1), (lat_min, 1), (0, 1)),
        piexif.GPSIFD.GPSLongitudeRef: b"E",
        piexif.GPSIFD.GPSLongitude: ((lon_deg, 1), (lon_min, 1), (0, 1)),
    }


class FixedScorer:
    def __init__(self, severity: float = 88.0):
        self.severity = severity

    def score(self, _raw):
        return SeverityResult(
            severity=self.severity,
            blockage_type="plastic",
            confidence=0.92,
            reason="Test blockage",
            raw={"provider": "mock"},
        )


@pytest.fixture
def spam_api(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'spam.db'}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    with factory() as db:
        db.add_all(
            [
                Drain(id="A", lat=6.5, lon=3.35, severity=20.0, criticality=0.8, mock=True),
                Drain(id="B", lat=6.52, lon=3.37, severity=25.0, criticality=0.8, mock=True),
            ]
        )
        db.commit()

    def dependency():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = dependency
    monkeypatch.setattr(rate_limit, "_requests_by_ip", {})
    monkeypatch.setattr(reports, "get_vision_provider", lambda: FixedScorer(88.0))
    monkeypatch.setattr(reports, "fetch_rainfall", load_sample_rainfall)
    settings = get_settings().model_copy()
    monkeypatch.setattr(reports, "get_settings", lambda: settings)
    with TestClient(app) as client:
        yield client, factory, settings
    app.dependency_overrides.pop(get_db)
    engine.dispose()


def test_duplicate_photo_at_same_drain_merges_without_skewing_priority(spam_api, monkeypatch):
    client, factory, _ = spam_api
    raw = _textured_image(seed=1)

    first = client.post(
        "/api/reports",
        files={"image": ("one.jpg", raw, "image/jpeg")},
        data={"lat": "6.5", "lon": "3.35", "reporter_id": "user-1"},
    )
    assert first.status_code == 200
    assert first.json()["is_duplicate"] is False

    # Even if a second scorer returned a different score, duplicate merge preserves drain severity.
    monkeypatch.setattr(reports, "get_vision_provider", lambda: FixedScorer(10.0))
    second = client.post(
        "/api/reports",
        files={"image": ("two.jpg", raw, "image/jpeg")},
        data={"lat": "6.5", "lon": "3.35", "reporter_id": "user-2"},
    )
    assert second.status_code == 200
    body = second.json()
    assert body["is_duplicate"] is True
    assert body["duplicate_of_report_id"] == first.json()["report_id"]
    assert "duplicate_photo_merged" in body["spam_flags"]
    assert body["suspicious"] is False
    with factory() as db:
        assert db.get(Drain, "A").severity == 88.0


def test_recycled_photo_far_away_is_flagged_suspicious(spam_api):
    client, factory, _ = spam_api
    raw = _textured_image(seed=2)

    first = client.post(
        "/api/reports",
        files={"image": ("a.jpg", raw, "image/jpeg")},
        data={"lat": "6.5", "lon": "3.35"},
    )
    assert first.status_code == 200

    # Re-upload the same photo at drain B (~3.1 km away)
    second = client.post(
        "/api/reports",
        files={"image": ("b.jpg", raw, "image/jpeg")},
        data={"lat": "6.52", "lon": "3.37"},
    )
    assert second.status_code == 200
    body = second.json()
    assert body["is_duplicate"] is True
    assert body["suspicious"] is True
    assert body["needs_review"] is True
    assert "recycled_image_far_location" in body["spam_flags"]
    with factory() as db:
        assert db.get(Drain, "B").severity == 25.0


def test_exif_vs_manual_gps_mismatch_flags_suspicious_and_lowers_reputation(spam_api):
    client, factory, _ = spam_api
    # EXIF GPS is at (6.5, 3.35), manual coordinates are at (6.52, 3.37) (~3.1 km apart)
    raw1 = _textured_image(seed=3, gps=_gps(6, 30, 3, 21))
    r1 = client.post(
        "/api/reports",
        files={"image": ("mismatch1.jpg", raw1, "image/jpeg")},
        data={"lat": "6.52", "lon": "3.37", "reporter_id": "spammer-9"},
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["suspicious"] is True
    assert b1["needs_review"] is True
    assert "exif_manual_gps_mismatch" in b1["spam_flags"]

    raw2 = _textured_image(seed=4, gps=_gps(6, 30, 3, 21))
    r2 = client.post(
        "/api/reports",
        files={"image": ("mismatch2.jpg", raw2, "image/jpeg")},
        data={"lat": "6.52", "lon": "3.37", "reporter_id": "spammer-9"},
    )
    assert r2.status_code == 200
    assert r2.json()["reporter_reputation"] < 1.0

    raw3 = _textured_image(seed=5)
    r3 = client.post(
        "/api/reports",
        files={"image": ("normal.jpg", raw3, "image/jpeg")},
        data={"lat": "6.52", "lon": "3.37", "reporter_id": "spammer-9"},
    )
    assert r3.status_code == 200
    b3 = r3.json()
    assert b3["suspicious"] is True
    assert "low_reporter_reputation" in b3["spam_flags"]
    with factory() as db:
        assert db.get(Drain, "B").severity == 25.0
        assert db.query(Report).filter(Report.suspicious.is_(True)).count() == 3
