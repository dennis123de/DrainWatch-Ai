"""Contract and smoke tests for every backend API endpoint."""

from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


def _make_png_bytes() -> bytes:
    img = Image.new("RGB", (64, 64), color=(80, 120, 90))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_all_contract_endpoints() -> None:
    with TestClient(app) as client:
        # 1. Health
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"
        assert "demo_mode" in r.json()

        # 2. List drains
        r = client.get("/api/drains?sort=risk&limit=5")
        assert r.status_code == 200
        drains = r.json()
        assert len(drains) == 5
        assert drains[0]["risk"] >= drains[1]["risk"]
        first_id = drains[0]["id"]

        # 3. Drain detail
        r = client.get(f"/api/drains/{first_id}")
        assert r.status_code == 200
        assert "risk_breakdown" in r.json()

        # 4. Zones
        r = client.get("/api/zones")
        assert r.status_code == 200
        assert r.json()["type"] == "FeatureCollection"
        assert len(r.json()["features"]) >= 1

        # 5. Rainfall
        r = client.get("/api/rainfall?lat=6.5&lon=3.35")
        assert r.status_code == 200
        assert "total_24h_mm" in r.json()

        # 6. Post report (mock vision provider)
        drains_before = client.get("/api/drains?sort=risk&limit=500").json()
        r = client.post(
            "/api/reports",
            files={"image": ("drain.png", _make_png_bytes(), "image/png")},
            data={"lat": "6.5068", "lon": "3.3445", "note": "Test blockage"},
        )
        assert r.status_code == 200
        rep = r.json()
        assert "report_id" in rep
        assert 0 <= rep["severity"] <= 100
        assert rep["drain_id"] is not None
        assert rep["rank_before"] is not None
        assert rep["rank_after"] is not None
        assert rep["rank_before"] == next(
            rank
            for rank, drain in enumerate(drains_before, start=1)
            if drain["id"] == rep["drain_id"]
        )
        drains_after = client.get("/api/drains?sort=risk&limit=500").json()
        assert rep["rank_after"] == next(
            rank
            for rank, drain in enumerate(drains_after, start=1)
            if drain["id"] == rep["drain_id"]
        )

        # 7. List reports
        r = client.get("/api/reports")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # 8. Optimise
        r = client.post("/api/optimise", json={"crews": 3, "hours": 8})
        assert r.status_code == 200
        opt = r.json()
        assert len(opt["plan"]) == 3
        assert "homes_protected_estimate" in opt

        # 9. Simulate
        r = client.post(
            "/api/simulate",
            json={"rainfall_mm": 60.0, "cleaned_drain_ids": [first_id]},
        )
        assert r.status_code == 200
        sim = r.json()
        assert "zones_before" in sim and "zones_after" in sim

        # 10. Cleanups create & complete
        r = client.post("/api/cleanups", json={"drain_id": first_id, "crew": "Crew 1"})
        assert r.status_code == 200
        cleanup_id = r.json()["id"]

        r = client.patch(f"/api/cleanups/{cleanup_id}/complete")
        assert r.status_code == 200
        assert r.json()["status"] == "completed"

        # 11. Impact
        r = client.get("/api/impact")
        assert r.status_code == 200
        imp = r.json()
        assert imp["drains_cleared"] >= 1
        assert "assumptions" in imp
