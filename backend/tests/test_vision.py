"""Vision contract, transport failures, image privacy, cache and offline tests."""

import base64
import hashlib
import json
from io import BytesIO

import httpx
import pytest
from PIL import Image
from pydantic import ValidationError

from app.config import get_settings
from app.services.vision import mock
from app.services.vision.base import VisionAssessment, VisionUnavailable, severity_level
from app.services.vision.provider import GeminiVisionProvider, get_vision_provider, prepare_image


def photo(number=0, size=(40, 30)):
    out = BytesIO()
    Image.new("RGB", size, (number, 80, 120)).save(out, "PNG")
    return out.getvalue()


def assessment(severity=85, confidence=0.9):
    return {
        "severity": severity,
        "level": severity_level(severity),
        "blockage_type": "plastic" if severity else "none",
        "confidence": confidence,
        "reason": "Visible obstruction in the drain opening.",
        "needs_review": False,
    }


def reply(value=None):
    return httpx.Response(
        200,
        json={
            "candidates": [
                {
                    "finishReason": "STOP",
                    "content": {
                        "parts": [
                            {"text": json.dumps(value if value is not None else assessment())}
                        ]
                    },
                }
            ]
        },
    )


def provider(handler, **kwargs):
    return GeminiVisionProvider(
        "test-key", "test-model", transport=httpx.MockTransport(handler), **kwargs
    )


@pytest.mark.parametrize("number", range(20))
def test_twenty_uncached_structured_runs(number):
    def handler(request):
        payload = json.loads(request.content)
        assert request.headers["x-goog-api-key"] == "test-key"
        assert "test-key" not in str(request.url)
        assert payload["generationConfig"]["responseJsonSchema"]["additionalProperties"] is False
        image = payload["contents"][0]["parts"][0]["inlineData"]
        assert image["mimeType"] == "image/jpeg"
        assert Image.open(BytesIO(base64.b64decode(image["data"]))).format == "JPEG"
        return reply(assessment(number * 5))

    result = provider(handler).score(photo(number))
    assert result.severity == number * 5
    assert result.raw["provider"] == "gemini"


@pytest.mark.parametrize(
    "field,value",
    [
        ("severity", 101),
        ("severity", -1),
        ("severity", "85"),
        ("severity", float("nan")),
        ("level", "low"),
        ("blockage_type", "none"),
        ("confidence", 2),
        ("reason", " "),
        ("needs_review", "false"),
        ("extra", 1),
    ],
)
def test_rejects_bad_contract(field, value):
    values = assessment()
    values[field] = value
    with pytest.raises(ValidationError):
        VisionAssessment.model_validate(values)


def test_low_confidence_forces_review():
    assert provider(lambda _: reply(assessment(confidence=0.2))).score(photo()).needs_review


def test_cache_reuses_only_identical_bytes_and_copies_result():
    calls = []
    scorer = provider(lambda request: calls.append(request) or reply(), cache_size=1)
    result = scorer.score(photo())
    result.raw["provider"] = "tampered"
    assert scorer.score(photo()).raw["provider"] == "gemini"
    assert len(calls) == 1
    scorer.score(photo(1))
    scorer.score(photo())
    assert len(calls) == 3


@pytest.mark.parametrize("failure", ["timeout", "429", "503", "bad-json", "blocked"])
def test_retry_then_success(failure, monkeypatch):
    monkeypatch.setattr("app.services.vision.provider.time.sleep", lambda _: None)
    calls = []

    def handler(request):
        calls.append(request)
        assert request.extensions["timeout"]["read"] == 4.0
        if len(calls) > 1:
            return reply()
        if failure == "timeout":
            raise httpx.ReadTimeout("timeout")
        if failure.isdigit():
            return httpx.Response(int(failure))
        if failure == "bad-json":
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {"finishReason": "STOP", "content": {"parts": [{"text": "not JSON"}]}}
                    ]
                },
            )
        return httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}})

    assert provider(handler).score(photo()).severity == 85
    assert len(calls) == 2


@pytest.mark.parametrize("status,expected_calls", [(403, 1), (400, 1), (503, 2)])
def test_failure_is_not_mock_and_not_cached(status, expected_calls, monkeypatch):
    monkeypatch.setattr("app.services.vision.provider.time.sleep", lambda _: None)
    calls = []
    scorer = provider(lambda request: calls.append(request) or httpx.Response(status))
    with pytest.raises(VisionUnavailable):
        scorer.score(photo())
    assert len(calls) == expected_calls
    assert not scorer.cache


def test_resize_strips_metadata_and_preserves_aspect_ratio():
    original = Image.new("RGB", (2400, 1200))
    exif = Image.Exif()
    exif[270] = "private metadata"
    buffer = BytesIO()
    original.save(buffer, "JPEG", exif=exif)
    result = Image.open(BytesIO(prepare_image(buffer.getvalue(), 1024)))
    assert result.size == (1024, 512)
    assert not result.getexif()


def test_bad_image_and_missing_key_do_not_call_network():
    def forbidden(_):
        pytest.fail("Network must not be called")

    with pytest.raises(VisionUnavailable):
        provider(forbidden).score(b"bad image")
    with pytest.raises(VisionUnavailable):
        GeminiVisionProvider("", "test").score(photo())


def test_demo_forces_offline_and_replays_hash(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "mock")
    monkeypatch.setenv("VISION_PROVIDER", "gemini")
    get_settings.cache_clear()

    def forbidden(*args, **kwargs):
        pytest.fail("Offline mode accessed network")

    monkeypatch.setattr(httpx.Client, "post", forbidden)
    samples, _ = mock.load_demo_scores()
    monkeypatch.setattr(
        mock,
        "load_demo_scores",
        lambda: (samples, {hashlib.sha256(photo()).hexdigest(): "MOCK-003"}),
    )
    try:
        result = get_vision_provider().score(photo())
        assert result.severity == 25
        assert result.raw["precomputed_photo_match"] is True
        assert result.reason.startswith("MOCK")
        assert get_vision_provider().score(photo(1)).raw["precomputed_photo_match"] is False
    finally:
        get_settings.cache_clear()


def test_review_required_report_preserves_drain(monkeypatch):
    from fastapi.testclient import TestClient

    from app.api import reports
    from app.db import SessionLocal
    from app.main import app
    from app.models import Drain
    from app.services import rate_limit
    from app.services.vision.base import SeverityResult

    class ReviewProvider:
        def score(self, image):
            return SeverityResult(
                severity=0,
                blockage_type="none",
                confidence=0,
                reason="Cannot assess this image",
                needs_review=True,
                raw={"provider": "gemini"},
            )

    monkeypatch.setattr(reports, "get_vision_provider", lambda: ReviewProvider())
    monkeypatch.setattr(rate_limit, "_requests_by_ip", {})
    with TestClient(app) as client:
        with SessionLocal() as db:
            drain = db.query(Drain).first()
            drain_id, lat, lon = drain.id, drain.lat, drain.lon
            before = (drain.severity, drain.status, drain.confidence)
        response = client.post(
            "/api/reports",
            files={"image": ("x.png", photo(), "image/png")},
            data={"lat": lat, "lon": lon},
        )
        assert response.status_code == 200
        assert response.json()["needs_review"] is True
        assert response.json()["mock"] is False
        with SessionLocal() as db:
            drain = db.get(Drain, drain_id)
            assert (drain.severity, drain.status, drain.confidence) == before


def test_provider_failure_does_not_save_report(monkeypatch):
    from fastapi.testclient import TestClient

    from app.api import reports
    from app.db import SessionLocal
    from app.main import app
    from app.models import Report
    from app.services import rate_limit

    class FailedProvider:
        def score(self, image):
            raise VisionUnavailable("Gemini unavailable")

    monkeypatch.setattr(reports, "get_vision_provider", lambda: FailedProvider())
    monkeypatch.setattr(rate_limit, "_requests_by_ip", {})
    with TestClient(app) as client:
        with SessionLocal() as db:
            count = db.query(Report).count()
        response = client.post(
            "/api/reports",
            files={"image": ("x.png", photo(), "image/png")},
            data={"lat": 6.5, "lon": 3.35},
        )
        assert response.status_code == 503
        with SessionLocal() as db:
            assert db.query(Report).count() == count
