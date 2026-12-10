"""What-if rainfall & cleanup simulation endpoint."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.zones import build_zones_geojson
from app.db import get_db
from app.schemas import SimulateIn, SimulateOut
from app.services.data_scope import query_visible_drains

router = APIRouter(prefix="/api/simulate", tags=["simulate"])


@router.post("", response_model=SimulateOut)
def run_simulation(body: SimulateIn, db: Session = Depends(get_db)) -> SimulateOut:
    drains = query_visible_drains(db).all()
    requested_cleaned_ids = set(body.cleaned_drain_ids)
    known_drain_ids = {drain.id for drain in drains}
    unknown_drain_ids = requested_cleaned_ids - known_drain_ids
    if unknown_drain_ids:
        raise HTTPException(
            status_code=404,
            detail=f"Drain not found: {', '.join(sorted(unknown_drain_ids))}",
        )
    cleaned_set = requested_cleaned_ids

    zones_before = build_zones_geojson(drains, body.rainfall_mm, cleaned_ids=set())
    zones_after = build_zones_geojson(drains, body.rainfall_mm, cleaned_ids=cleaned_set)

    before_risks = [f["properties"]["risk"] for f in zones_before.get("features", [])]
    after_risks = [f["properties"]["risk"] for f in zones_after.get("features", [])]
    avg_before = round(sum(before_risks) / len(before_risks), 1) if before_risks else 0.0
    avg_after = round(sum(after_risks) / len(after_risks), 1) if after_risks else 0.0
    homes_protected = sum(d.homes_exposed for d in drains if d.id in cleaned_set)

    return SimulateOut(
        zones_before=zones_before,
        zones_after=zones_after,
        summary={
            "rainfall_mm": body.rainfall_mm,
            "cleaned_count": len(cleaned_set),
            "avg_risk_before": avg_before,
            "avg_risk_after": avg_after,
            "homes_protected_estimate": homes_protected,
            "note": "Heuristic estimate only, not hydraulic modelling.",
        },
    )
