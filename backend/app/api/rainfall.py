"""Rainfall forecast endpoint."""

from fastapi import APIRouter, Query

from app.schemas import RainfallOut
from app.services.rainfall import fetch_rainfall

router = APIRouter(prefix="/api/rainfall", tags=["rainfall"])


@router.get("", response_model=RainfallOut)
def get_rainfall(
    lat: float = Query(default=6.5),
    lon: float = Query(default=3.35),
) -> RainfallOut:
    return fetch_rainfall(lat, lon)
