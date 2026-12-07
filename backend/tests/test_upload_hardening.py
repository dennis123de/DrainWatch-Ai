"""Upload validation, rate limiting, and OpenAPI documentation tests."""

from io import BytesIO
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.api import reports
from app.main import app
from app.services import rate_limit


def _make_png_bytes() -> bytes:
    image = Image.new("RGB", (16, 16), color=(60, 100, 80))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _post_report(client: TestClient, image_bytes: bytes, filename: str = "drain.png"):
    return client.post(
        "/api/reports",
        files={"image": (filename, image_bytes, "image/png")},
        data={"lat": "6.5068", "lon": "3.3445"},
    )


@pytest.fixture(autouse=True)
def reset_upload_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit, "_requests_by_ip", {})
    monkeypatch.setattr(rate_limit, "_last_pruned_at", 0.0)


def test_report_rejects_non_image_upload() -> None:
    with TestClient(app) as client:
        response = _post_report(client, b"not an image")

    assert response.status_code == 415


def test_report_rejects_upload_over_configured_size(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        reports,
        "get_settings",
        lambda: SimpleNamespace(UPLOAD_MAX_MB=1),
    )
    oversized = b"x" * (1024 * 1024 + 1)

    with TestClient(app) as client:
        response = _post_report(client, oversized)

    assert response.status_code == 413


def test_report_rate_limit_is_per_ip_and_returns_retry_after(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(rate_limit, "MAX_UPLOADS_PER_IP", 2)
    image_bytes = _make_png_bytes()

    with TestClient(app, client=("192.0.2.1", 1234)) as first_client:
        assert _post_report(first_client, image_bytes).status_code == 200
        assert _post_report(first_client, image_bytes).status_code == 200
        limited = _post_report(first_client, image_bytes)

    with TestClient(app, client=("192.0.2.2", 1234)) as second_client:
        other_ip = _post_report(second_client, image_bytes)

    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) >= 1
    assert other_ip.status_code == 200


def test_docs_and_openapi_include_upload_error_responses() -> None:
    with TestClient(app) as client:
        docs = client.get("/docs")
        openapi = client.get("/openapi.json")

    assert docs.status_code == 200
    assert openapi.status_code == 200
    report_post = openapi.json()["paths"]["/api/reports"]["post"]
    assert {"413", "415", "429"} <= report_post["responses"].keys()
