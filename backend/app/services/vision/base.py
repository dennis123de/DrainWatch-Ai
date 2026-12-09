"""Abstract base class and result schema for drain blockage vision scoring."""

from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas import BlockageType


def severity_level(value: float) -> str:
    """Four-level rubric shared by prompts, demo scores and evaluation."""
    return "none" if value == 0 else "low" if value < 34 else "moderate" if value < 67 else "severe"


class VisionAssessment(BaseModel):
    """Strict model-facing JSON contract; metadata is added by the service."""

    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    severity: float = Field(ge=0, le=100)
    level: Literal["none", "low", "moderate", "severe"]
    blockage_type: BlockageType
    confidence: float = Field(ge=0, le=1)
    reason: str = Field(min_length=1, max_length=600)
    needs_review: bool

    @model_validator(mode="after")
    def consistent(self):
        if self.level != severity_level(self.severity):
            raise ValueError("Level does not match severity rubric")
        if not self.reason.strip():
            raise ValueError("Reason must explain visible evidence")
        if (self.severity == 0) != (self.blockage_type == "none"):
            raise ValueError("Zero severity must use blockage_type none")
        self.needs_review = self.needs_review or self.confidence < 0.7
        return self


class VisionUnavailable(RuntimeError):
    """Scoring failed; callers must not replace it with a live-looking mock."""


class SeverityResult(BaseModel):
    """Structured output returned by any VisionProvider."""

    severity: float = Field(ge=0, le=100)
    blockage_type: BlockageType
    confidence: float = Field(ge=0, le=1)
    reason: str
    needs_review: bool = False
    raw: dict = Field(default_factory=dict)


class VisionProvider(ABC):
    """Interface for scoring drain blockage photos."""

    @abstractmethod
    def score(self, image_bytes: bytes) -> SeverityResult:
        """Analyse image bytes and return structured blockage severity."""
