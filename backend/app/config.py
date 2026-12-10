"""Application configuration via environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime settings loaded from environment / .env."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_VERSION: str = "0.1.0"
    DATABASE_URL: str = f"sqlite:///{(ROOT_DIR / 'drainwatch.db').as_posix()}"
    VISION_PROVIDER: str = "mock"
    VISION_API_KEY: str = ""
    VISION_MODEL: str = "gemini-3.5-flash-lite"
    VISION_TIMEOUT_SECONDS: float = Field(default=4.0, gt=0, le=30)
    VISION_MAX_RETRIES: int = Field(default=1, ge=0, le=3)
    VISION_MAX_IMAGE_EDGE: int = Field(default=1024, ge=128, le=2048)
    VISION_CACHE_SIZE: int = Field(default=256, ge=1, le=4096)
    RAIN_REF_MM: float = 50.0
    DEMO_MODE: str = "mock"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    UPLOAD_MAX_MB: int = 10

    # Risk model constants (docs/RISK_MODEL.md)
    RISK_CRIT_BASE: float = 0.25
    RISK_CRIT_WEIGHT: float = 0.75
    RISK_RAIN_BASE: float = 0.30
    RISK_RAIN_WEIGHT: float = 0.70

    # Optimiser & impact heuristic constants
    CLEANUP_BASE_MIN: float = 30.0
    CLEANUP_SEVERITY_MIN: float = 90.0
    TRAVEL_SPEED_KMH: float = 15.0
    DRAIN_VOLUME_ASSUMPTION_KG: float = 75.0
    MATCH_RADIUS_M: float = Field(default=150.0, ge=0, le=10000, allow_inf_nan=False)
    GPS_MISMATCH_M: float = Field(default=500.0, ge=0, le=100000, allow_inf_nan=False)
    DHASH_MAX_DISTANCE: int = Field(default=6, ge=0, le=64)
    REPORT_ANALYSIS_TIMEOUT_SECONDS: float = Field(default=7.0, gt=0, le=30)

    DATA_DIR: Path = ROOT_DIR / "data"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
