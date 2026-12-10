"""Pydantic v2 schemas matching docs/API_CONTRACT.md."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, computed_field

BlockageType = Literal["plastic", "sediment", "mixed", "vegetation", "other", "none"]
DrainStatus = Literal["reported", "scheduled", "cleared", "unverified"]


class HealthOut(BaseModel):
    status: str
    version: str
    demo_mode: str
    vision_provider: str


class RiskBreakdown(BaseModel):
    severity: float
    criticality: float
    rainfall: float


class DrainOut(BaseModel):
    id: str
    lat: float
    lon: float
    name: str | None = None
    severity: float | None = None
    blockage_type: BlockageType = "none"
    confidence: float = 0.0
    homes_exposed: int = 0
    criticality: float = 0.0
    risk: float = 0.0
    risk_breakdown: RiskBreakdown
    status: DrainStatus = "reported"
    last_report_at: datetime | None = None
    mock: bool = True


class ReportOut(BaseModel):
    id: str
    drain_id: str | None = None
    lat: float
    lon: float
    note: str | None = None
    severity: float
    blockage_type: BlockageType
    confidence: float
    reason: str
    needs_review: bool
    is_duplicate: bool = False
    duplicate_of_report_id: str | None = None
    suspicious: bool = False
    spam_flags: list[str] = Field(default_factory=list)
    created_at: datetime

    @computed_field
    @property
    def candidate_new_drain(self) -> bool:
        return self.drain_id is None


class DrainDetailOut(DrainOut):
    reports: list[ReportOut] = Field(default_factory=list)


class ReportCreateOut(BaseModel):
    report_id: str
    drain_id: str | None
    severity: float
    blockage_type: BlockageType
    confidence: float
    reason: str
    needs_review: bool
    new_risk: float
    rank_before: int | None
    rank_after: int | None
    is_duplicate: bool = False
    duplicate_of_report_id: str | None = None
    suspicious: bool = False
    spam_flags: list[str] = Field(default_factory=list)
    reporter_reputation: float = 1.0
    mock: bool = True

    @computed_field
    @property
    def candidate_new_drain(self) -> bool:
        return self.drain_id is None


class HourlyRain(BaseModel):
    t: str
    mm: float


class RainfallOut(BaseModel):
    source: str
    mock: bool = True
    fetched_at: str
    hourly: list[HourlyRain]
    total_24h_mm: float
    total_72h_mm: float


class GeoPoint(BaseModel):
    lat: float
    lon: float


class OptimiseIn(BaseModel):
    crews: int = Field(ge=0, le=50)
    hours: float = Field(gt=0, le=72)
    rainfall_mm: float | None = Field(default=None, ge=0)
    start: GeoPoint | None = None


class OptimisedStop(BaseModel):
    drain_id: str
    eta_min: float
    duration_min: float


class CrewPlan(BaseModel):
    crew: str
    order: list[OptimisedStop]


class OptimiseOut(BaseModel):
    plan: list[CrewPlan]
    homes_protected_estimate: int
    risk_reduced: float
    unscheduled: list[str]
    assumptions: dict[str, Any]


class SimulateIn(BaseModel):
    rainfall_mm: float = Field(ge=0, le=500)
    cleaned_drain_ids: list[str] = Field(default_factory=list)


class SimulateOut(BaseModel):
    zones_before: dict[str, Any]
    zones_after: dict[str, Any]
    summary: dict[str, Any]


class CleanupCreateIn(BaseModel):
    drain_id: str
    crew: str | None = None


class CleanupOut(BaseModel):
    id: str
    drain_id: str
    crew_name: str | None
    status: str
    verified: bool
    created_at: datetime
    completed_at: datetime | None = None
    before_report_id: str | None = None
    after_report_id: str | None = None
    needs_review: bool = False
    after_severity: float | None = None
    after_blockage_type: BlockageType | None = None
    after_confidence: float | None = None
    after_reason: str | None = None
    new_risk: float | None = None
    mock: bool = False


class ImpactOut(BaseModel):
    drains_cleared: int
    homes_protected_estimate: int
    waste_removed_kg_estimate: float
    assumptions: dict[str, Any]
