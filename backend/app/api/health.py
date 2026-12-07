"""Health check endpoint."""

from fastapi import APIRouter

from app.config import get_settings
from app.schemas import HealthOut

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    settings = get_settings()
    return HealthOut(
        status="ok",
        version=settings.APP_VERSION,
        demo_mode=settings.DEMO_MODE,
        vision_provider=settings.VISION_PROVIDER,
    )
