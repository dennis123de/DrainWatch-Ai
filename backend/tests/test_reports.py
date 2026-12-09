"""BE-02 reporting: GPS, matching, repeat observations, atomicity and timing."""

import struct
import threading
import time
from io import BytesIO

import piexif
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api import reports
from app.config import get_settings
from app.db import Base, get_db
from app.main import app
from app.models import Drain, Report
from app.services import matching, rate_limit
from app.services.rainfall import load_sample_rainfall
from app.services.vision.base import SeverityResult


def image(gps=None):
    buffer = BytesIO()
    picture = Image.new("RGB", (48, 48), (50, 80, 90))
    kwargs = {"exif": piexif.dump({"GPS": gps})} if gps else {}
    picture.save(buffer, "JPEG", **kwargs)
    return buffer.getvalue()


def gps(lat_ref=b"N", lon_ref=b"E"):
    return {
        piexif.GPSIFD.GPSLatitudeRef: lat_ref,
        piexif.GPSIFD.GPSLatitude: ((6, 1), (30, 1), (0, 1)),
        piexif.GPSIFD.GPSLongitudeRef: lon_ref,
        piexif.GPSIFD.GPSLongitude: ((3, 1), (21, 1), (0, 1)),
    }


class Scorer:
    def score(self, raw):
        return SeverityResult(
            severity=90,
            blockage_type="plastic",
            confidence=0.9,
            reason="Test obstruction",
            raw={"provider": "mock"},
        )


@pytest.fixture
def api(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'reports.db'}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    with factory() as db:
        db.add_all(
            [
                Drain(id="A", lat=6.5, lon=3.35, severity=10, criticality=0.8, mock=True),
                Drain(id="B", lat=6.501, lon=3.35, severity=60, criticality=0.8, mock=True),
            ]
        )
        db.commit()

    def dependency():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = dependency
    monkeypatch.setattr(rate_limit, "_requests_by_ip", {})
    monkeypatch.setattr(reports, "get_vision_provider", lambda: Scorer())
    monkeypatch.setattr(reports, "fetch_rainfall", load_sample_rainfall)
    settings = get_settings().model_copy()
    monkeypatch.setattr(reports, "get_settings", lambda: settings)
    with TestClient(app) as client:
        yield client, factory, settings
    app.dependency_overrides.pop(get_db)
    engine.dispose()


def post(client, data=None, raw=None):
    return client.post(
        "/api/reports",
        files={"image": ("drain.jpg", raw or image(), "image/jpeg")},
        data={"lat": 6.5, "lon": 3.35} if data is None else data,
    )


def test_exif_only_report_stores_coordinates_and_updates_rank(api):
    client, factory, _ = api
    start = time.perf_counter()
    response = post(client, {}, image(gps()))
    elapsed = time.perf_counter() - start
    assert response.status_code == 200
    body = response.json()
    assert body["drain_id"] == "A"
    assert body["candidate_new_drain"] is False
    assert (body["rank_before"], body["rank_after"]) == (2, 1)
    assert elapsed < 8  # Local mocked providers only, not a live latency claim.
    with factory() as db:
        row = db.get(Report, body["report_id"])
        assert (row.lat, row.lon, row.exif_lat, row.exif_lon) == (6.5, 3.35, 6.5, 3.35)
        assert row.photo_path is None
        assert db.get(Drain, "A").severity == 90
    ranked = client.get("/api/drains").json()
    assert ranked[0]["id"] == "A"
    assert ranked[0]["risk"] == body["new_risk"]


def test_manual_pair_overrides_exif_without_mixing(api):
    client, factory, _ = api
    response = post(client, {"lat": 6.501, "lon": 3.35}, image(gps()))
    assert response.json()["drain_id"] == "B"
    with factory() as db:
        row = db.get(Report, response.json()["report_id"])
        assert row.lat == 6.501 and row.exif_lat == 6.5


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"lat": 6.5},
        {"lon": 3.35},
        {"lat": 91, "lon": 0},
        {"lat": 0, "lon": -181},
        {"lat": "nan", "lon": 3.35},
        {"lat": 6.5, "lon": "inf"},
    ],
)
def test_invalid_coordinates_rejected_before_scoring(api, monkeypatch, data):
    client, factory, _ = api

    def forbidden():
        pytest.fail("Invalid coordinates reached vision provider")

    monkeypatch.setattr(reports, "get_vision_provider", forbidden)
    assert post(client, data).status_code == 422
    with factory() as db:
        assert db.query(Report).count() == 0


def test_partial_manual_pair_does_not_mix_with_exif(api):
    client, _, _ = api
    assert post(client, {"lat": 6.501}, image(gps())).status_code == 422


def test_repeat_reports_share_one_drain_and_keep_history(api):
    client, factory, _ = api
    first = post(client).json()
    second = post(client, {"lat": 6.5001, "lon": 3.35}).json()
    assert first["report_id"] != second["report_id"]
    assert first["drain_id"] == second["drain_id"] == "A"
    with factory() as db:
        assert db.query(Drain).count() == 2
        assert db.query(Report).filter(Report.drain_id == "A").count() == 2
    assert len(client.get("/api/drains/A").json()["reports"]) == 2


def test_unmatched_candidate_is_flagged_not_created(api):
    client, factory, settings = api
    settings.MATCH_RADIUS_M = 5
    body = post(client, {"lat": 6.5005, "lon": 3.35}).json()
    assert body["drain_id"] is None
    assert body["candidate_new_drain"] is True
    assert body["needs_review"] is True
    assert body["rank_before"] is body["rank_after"] is None
    assert client.get("/api/reports").json()[0]["candidate_new_drain"] is True
    with factory() as db:
        assert db.query(Drain).count() == 2
        assert db.get(Drain, "A").severity == 10


def test_exact_radius_boundary_is_inclusive(api):
    client, _, settings = api
    settings.MATCH_RADIUS_M = matching.haversine_km(6.4999, 3.35, 6.5, 3.35) * 1000
    assert post(client, {"lat": 6.4999, "lon": 3.35}).json()["drain_id"] == "A"


def test_vision_and_rainfall_run_concurrently(api, monkeypatch):
    client, _, _ = api
    barrier = threading.Barrier(2, timeout=2)

    class WaitingScorer(Scorer):
        def score(self, raw):
            barrier.wait()
            return super().score(raw)

    def weather():
        barrier.wait()
        return load_sample_rainfall()

    monkeypatch.setattr(reports, "get_vision_provider", lambda: WaitingScorer())
    monkeypatch.setattr(reports, "fetch_rainfall", weather)
    assert post(client).status_code == 200


def test_analysis_timeout_never_writes_late_result(api, monkeypatch):
    client, factory, settings = api
    settings.REPORT_ANALYSIS_TIMEOUT_SECONDS = 0.05
    release = threading.Event()
    finished = threading.Event()

    class SlowScorer(Scorer):
        def score(self, raw):
            release.wait(timeout=2)
            finished.set()
            return super().score(raw)

    monkeypatch.setattr(reports, "get_vision_provider", lambda: SlowScorer())
    try:
        assert post(client).status_code == 504
    finally:
        release.set()
        assert finished.wait(timeout=2)
    with factory() as db:
        assert db.query(Report).count() == 0
        assert db.get(Drain, "A").severity == 10


def test_exif_south_west_and_corruption(monkeypatch):
    assert matching.extract_exif_gps(image(gps(b"S", b"W"))) == (-6.5, -3.35)
    assert matching.extract_exif_gps(image(gps(b"X", b"E"))) == (None, None)
    malformed = gps()
    malformed[piexif.GPSIFD.GPSLatitude] = ((91, 1), (0, 1), (0, 1))
    assert matching.extract_exif_gps(image(malformed)) == (None, None)
    raw = image(gps())

    def broken(_):
        raise struct.error("Truncated metadata")

    monkeypatch.setattr(piexif, "load", broken)
    assert matching.extract_exif_gps(raw) == (None, None)


def test_commit_failure_rolls_back_report_and_drain(api, monkeypatch):
    client, factory, _ = api
    original_commit = factory.class_.commit

    def fail_report_commit(session):
        if any(isinstance(row, Report) for row in session.new):
            session.flush()  # Exercise rollback after both INSERT and UPDATE reach the DB.
            raise RuntimeError("Simulated commit failure")
        return original_commit(session)

    monkeypatch.setattr(factory.class_, "commit", fail_report_commit)
    with pytest.raises(RuntimeError, match="Simulated commit failure"):
        post(client)
    with factory() as db:
        assert db.query(Report).count() == 0
        assert db.get(Drain, "A").severity == 10
