"""Heuristic impact summary service."""

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Drain
from app.schemas import ImpactOut
from app.services.data_scope import query_visible_drains


def compute_impact(db: Session) -> ImpactOut:
    settings = get_settings()
    cleared_drains = query_visible_drains(db).filter(Drain.status == "cleared").all()
    homes_protected = sum(d.homes_exposed for d in cleared_drains)
    waste_kg = sum(
        ((d.severity if d.severity is not None else 50.0) / 100.0)
        * settings.DRAIN_VOLUME_ASSUMPTION_KG
        for d in cleared_drains
    )
    return ImpactOut(
        drains_cleared=len(cleared_drains),
        homes_protected_estimate=homes_protected,
        waste_removed_kg_estimate=round(waste_kg, 1),
        assumptions={
            "drain_volume_assumption_kg": settings.DRAIN_VOLUME_ASSUMPTION_KG,
            "note": "All impact numbers are heuristic estimates, not measured tonnage.",
        },
    )
