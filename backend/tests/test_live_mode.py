import asyncio
import json
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api import cleanups, optimise, reports, simulate
from app.db import Base
from app.models import CleanupJob, Drain, Report
from app.schemas import CleanupCreateIn, OptimiseIn, SimulateIn
from app.services import data_scope, geo_loader, impact


def _write_zones(path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {"id": "CAT-001", "homes_exposed": 12},
                        "geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [
                                    [3.34, 6.48],
                                    [3.36, 6.48],
                                    [3.36, 6.50],
                                    [3.34, 6.50],
                                    [3.34, 6.48],
                                ]
                            ],
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )


def _drain(drain_id: str, *, mock: bool, status: str, homes_exposed: int) -> Drain:
    return Drain(
        id=drain_id,
        lat=6.49,
        lon=3.35,
        severity=80.0,
        blockage_type="plastic",
        confidence=0.8,
        homes_exposed=homes_exposed,
        criticality=0.8,
        catchment_id="CAT-001",
        status=status,
        mock=mock,
    )


def _report(report_id: str, drain_id: str | None) -> Report:
    return Report(
        id=report_id,
        drain_id=drain_id,
        lat=6.49,
        lon=3.35,
        severity=80.0,
        blockage_type="plastic",
        confidence=0.8,
        reason="Test observation",
        raw_ai_output="{}",
        needs_review=drain_id is None,
    )


def test_live_mode_scopes_demo_apis_to_real_geo_records(tmp_path, monkeypatch) -> None:
    settings = SimpleNamespace(DEMO_MODE="live", DATA_DIR=tmp_path)
    monkeypatch.setattr(data_scope, "get_settings", lambda: settings)
    monkeypatch.setattr(geo_loader, "get_settings", lambda: settings)
    _write_zones(tmp_path / "processed" / "zones.geojson")

    engine = create_engine(f"sqlite:///{tmp_path / 'live.db'}")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    with session_factory() as db:
        db.add_all(
            [
                _drain(
                    "DRN-MOCK-ACTIVE",
                    mock=True,
                    status="reported",
                    homes_exposed=500,
                ),
                _drain(
                    "DRN-MOCK-CLEARED",
                    mock=True,
                    status="cleared",
                    homes_exposed=300,
                ),
                _drain("DRN-REAL", mock=False, status="reported", homes_exposed=12),
                _report("RPT-MOCK", "DRN-MOCK-ACTIVE"),
                _report("RPT-REAL", "DRN-REAL"),
                _report("RPT-CANDIDATE", None),
                CleanupJob(
                    id="CLN-MOCK",
                    drain_id="DRN-MOCK-ACTIVE",
                    crew_name="Crew 1",
                    status="scheduled",
                    verified=False,
                ),
            ]
        )
        db.commit()

        assert [
            drain.id for drain in data_scope.query_visible_drains(db).order_by(Drain.id).all()
        ] == ["DRN-REAL"]
        visible_reports = reports.list_reports(drain_id=None, db=db)
        assert {report.id for report in visible_reports} == {
            "RPT-REAL",
            "RPT-CANDIDATE",
        }

        plan = optimise.run_optimise(OptimiseIn(crews=1, hours=3.0, rainfall_mm=50.0), db=db)
        planned_ids = {stop.drain_id for crew in plan.plan for stop in crew.order} | set(
            plan.unscheduled
        )
        assert planned_ids == {"DRN-REAL"}

        simulation = simulate.run_simulation(
            SimulateIn(rainfall_mm=50.0, cleaned_drain_ids=["DRN-REAL"]),
            db=db,
        )
        before_risk = simulation.zones_before["features"][0]["properties"]["risk"]
        after_risk = simulation.zones_after["features"][0]["properties"]["risk"]
        assert before_risk > after_risk
        assert simulation.summary["homes_protected_estimate"] == 12

        with pytest.raises(HTTPException) as missing_mock:
            cleanups.create_cleanup(
                CleanupCreateIn(drain_id="DRN-MOCK-ACTIVE", crew="Crew 1"),
                db=db,
            )
        assert missing_mock.value.status_code == 404
        with pytest.raises(HTTPException) as missing_mock_job:
            asyncio.run(cleanups.complete_cleanup("CLN-MOCK", None, db))
        assert missing_mock_job.value.status_code == 404

        cleanup = cleanups.create_cleanup(
            CleanupCreateIn(drain_id="DRN-REAL", crew="Crew 1"),
            db=db,
        )
        completed = asyncio.run(cleanups.complete_cleanup(cleanup.id, None, db))
        assert completed.status == "completed"
        assert db.query(Drain).filter_by(id="DRN-REAL").one().status == "cleared"

        summary = impact.compute_impact(db)
        assert summary.drains_cleared == 1
        assert summary.homes_protected_estimate == 12
        assert summary.waste_removed_kg_estimate == 60.0
        assert "heuristic" in summary.assumptions["note"].lower()

        with pytest.raises(HTTPException) as unknown_sim_drain:
            simulate.run_simulation(
                SimulateIn(rainfall_mm=50.0, cleaned_drain_ids=["DRN-MOCK-ACTIVE"]),
                db=db,
            )
        assert unknown_sim_drain.value.status_code == 404

    engine.dispose()
