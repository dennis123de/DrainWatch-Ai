"""Catchment zones GeoJSON endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import Drain
from app.services.geo_loader import load_zones_geojson
from app.services.rainfall import fetch_rainfall
from app.services.risk import compute_risk

router = APIRouter(prefix="/api/zones", tags=["zones"])


def build_zones_geojson(
    drains: list[Drain],
    rain_24h_mm: float,
    cleaned_ids: set[str] | None = None,
) -> dict:
    zones = load_zones_geojson()
    cleaned = cleaned_ids or set()
    by_zone: dict[str, list[float]] = {}
    homes_by_zone: dict[str, int] = {}

    for d in drains:
        zid = d.catchment_id or "ZONE-A"
        eff_sev = 0.0 if (d.status == "cleared" or d.id in cleaned) else d.severity
        risk, _ = compute_risk(eff_sev, d.criticality, rain_24h_mm)
        by_zone.setdefault(zid, []).append(risk)
        homes_by_zone[zid] = homes_by_zone.get(zid, 0) + d.homes_exposed

    for feat in zones.get("features", []):
        props = feat.setdefault("properties", {})
        zid = props.get("id", "")
        risks = by_zone.get(zid, [])
        avg_risk = round(sum(risks) / len(risks), 1) if risks else 0.0
        props["risk"] = avg_risk
        props["drain_count"] = len(risks)
        props["homes_exposed"] = homes_by_zone.get(zid, props.get("homes_exposed", 0))
        props["estimate_note"] = "Heuristic index, not hydraulic modelling"

    return zones


@router.get("")
def get_zones(db: Session = Depends(get_db)) -> dict:
    rain = fetch_rainfall()
    query = db.query(Drain)
    if get_settings().DEMO_MODE != "mock":
        query = query.filter(Drain.mock.is_(False))
    drains = query.all()
    return build_zones_geojson(drains, rain.total_24h_mm)
