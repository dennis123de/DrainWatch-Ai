"""Impact summary endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import ImpactOut
from app.services.impact import compute_impact

router = APIRouter(prefix="/api/impact", tags=["impact"])


@router.get("", response_model=ImpactOut)
def get_impact(db: Session = Depends(get_db)) -> ImpactOut:
    return compute_impact(db)
