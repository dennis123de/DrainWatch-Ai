"""Crew route optimiser endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import OptimiseIn, OptimiseOut
from app.services.data_scope import query_visible_drains
from app.services.optimiser import optimise_crews
from app.services.rainfall import fetch_rainfall

router = APIRouter(prefix="/api/optimise", tags=["optimise"])


@router.post("", response_model=OptimiseOut)
def run_optimise(body: OptimiseIn, db: Session = Depends(get_db)) -> OptimiseOut:
    rain_mm = body.rainfall_mm if body.rainfall_mm is not None else fetch_rainfall().total_24h_mm
    drains = query_visible_drains(db).all()
    return optimise_crews(
        drains=drains,
        crews=body.crews,
        hours=body.hours,
        rainfall_mm=rain_mm,
        start=body.start,
    )
