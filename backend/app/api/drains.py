"""Drains endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import Drain
from app.schemas import DrainDetailOut, DrainOut, ReportOut
from app.services.rainfall import fetch_rainfall
from app.services.risk import compute_risk

router = APIRouter(prefix="/api/drains", tags=["drains"])


def _to_drain_out(d: Drain, rain_24h_mm: float) -> DrainOut:
    effective_sev = 0.0 if d.status == "cleared" else d.severity
    risk, breakdown = compute_risk(effective_sev, d.criticality, rain_24h_mm)
    return DrainOut(
        id=d.id,
        lat=d.lat,
        lon=d.lon,
        name=d.name,
        severity=d.severity,
        blockage_type=d.blockage_type,  # type: ignore[arg-type]
        confidence=d.confidence,
        homes_exposed=d.homes_exposed,
        criticality=d.criticality,
        risk=risk,
        risk_breakdown=breakdown,
        status=d.status,  # type: ignore[arg-type]
        last_report_at=d.last_report_at,
        mock=d.mock,
    )


@router.get("", response_model=list[DrainOut])
def list_drains(
    sort: str = Query(default="risk", pattern="^(risk|severity)$"),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[DrainOut]:
    rain = fetch_rainfall()
    query = db.query(Drain)
    if get_settings().DEMO_MODE != "mock":
        query = query.filter(Drain.mock.is_(False))
    drains = query.order_by(Drain.id).all()
    items = [_to_drain_out(d, rain.total_24h_mm) for d in drains]
    if sort == "severity":
        items.sort(key=lambda x: x.severity or 0.0, reverse=True)
    else:
        items.sort(key=lambda x: x.risk, reverse=True)
    return items[:limit]


@router.get("/{drain_id}", response_model=DrainDetailOut)
def get_drain(drain_id: str, db: Session = Depends(get_db)) -> DrainDetailOut:
    query = db.query(Drain).filter(Drain.id == drain_id)
    if get_settings().DEMO_MODE != "mock":
        query = query.filter(Drain.mock.is_(False))
    drain = query.first()
    if not drain:
        raise HTTPException(status_code=404, detail="Drain not found")
    rain = fetch_rainfall(drain.lat, drain.lon)
    base = _to_drain_out(drain, rain.total_24h_mm)
    reports = [
        ReportOut(
            id=r.id,
            drain_id=r.drain_id,
            lat=r.lat,
            lon=r.lon,
            note=r.note,
            severity=r.severity,
            blockage_type=r.blockage_type,  # type: ignore[arg-type]
            confidence=r.confidence,
            reason=r.reason,
            needs_review=r.needs_review,
            created_at=r.created_at,
        )
        for r in sorted(drain.reports, key=lambda x: x.created_at, reverse=True)
    ]
    return DrainDetailOut(**base.model_dump(), reports=reports)
