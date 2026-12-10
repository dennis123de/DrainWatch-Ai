"""Smoke tests for the greedy crew route optimiser."""

from app.models import Drain
from app.schemas import GeoPoint
from app.services.optimiser import optimise_crews


def _sample_drains() -> list[Drain]:
    return [
        Drain(
            id="D1",
            lat=6.500,
            lon=3.350,
            severity=90.0,
            homes_exposed=150,
            criticality=0.9,
            status="reported",
        ),
        Drain(
            id="D2",
            lat=6.505,
            lon=3.355,
            severity=60.0,
            homes_exposed=80,
            criticality=0.6,
            status="reported",
        ),
        Drain(
            id="D3",
            lat=6.510,
            lon=3.360,
            severity=0.0,
            homes_exposed=200,
            criticality=0.95,
            status="cleared",
        ),
    ]


def test_optimiser_zero_crews() -> None:
    out = optimise_crews(_sample_drains(), crews=0, hours=8.0, rainfall_mm=42.0)
    assert out.plan == []
    assert out.homes_protected_estimate == 0
    assert set(out.unscheduled) == {"D1", "D2"}


def test_optimiser_schedules_blocked_drains() -> None:
    out = optimise_crews(_sample_drains(), crews=2, hours=8.0, rainfall_mm=42.0)
    scheduled = [stop.drain_id for crew in out.plan for stop in crew.order]
    assert "D1" in scheduled
    assert "D2" in scheduled
    assert "D3" not in scheduled
    assert out.homes_protected_estimate == 230
    assert "note" in out.assumptions


def test_optimiser_tiny_time_budget_leaves_drains_unscheduled() -> None:
    out = optimise_crews(
        _sample_drains(),
        crews=1,
        hours=0.01,
        rainfall_mm=42.0,
        start=GeoPoint(lat=6.500, lon=3.350),
    )

    assert out.plan[0].order == []
    assert out.unscheduled == ["D1", "D2"]


def test_optimiser_route_changes_with_crew_start_location() -> None:
    drains = [
        Drain(
            id="WEST",
            lat=6.500,
            lon=3.350,
            severity=60.0,
            homes_exposed=100,
            criticality=0.5,
            status="reported",
        ),
        Drain(
            id="EAST",
            lat=6.500,
            lon=3.370,
            severity=60.0,
            homes_exposed=100,
            criticality=0.5,
            status="reported",
        ),
    ]

    west_start = optimise_crews(
        drains,
        crews=1,
        hours=2.0,
        rainfall_mm=42.0,
        start=GeoPoint(lat=6.500, lon=3.350),
    )
    east_start = optimise_crews(
        drains,
        crews=1,
        hours=2.0,
        rainfall_mm=42.0,
        start=GeoPoint(lat=6.500, lon=3.370),
    )

    assert west_start.plan[0].order[0].drain_id == "WEST"
    assert east_start.plan[0].order[0].drain_id == "EAST"


def test_optimiser_breaks_exact_ties_by_drain_id() -> None:
    drains = [
        Drain(
            id="D2",
            lat=6.500,
            lon=3.350,
            severity=60.0,
            homes_exposed=100,
            criticality=0.5,
            status="reported",
        ),
        Drain(
            id="D1",
            lat=6.500,
            lon=3.350,
            severity=60.0,
            homes_exposed=100,
            criticality=0.5,
            status="reported",
        ),
    ]
    out = optimise_crews(
        drains,
        crews=1,
        hours=2.0,
        rainfall_mm=42.0,
        start=GeoPoint(lat=6.500, lon=3.350),
    )

    assert out.plan[0].order[0].drain_id == "D1"
