"""Abstract base class and result schema for drain blockage vision scoring."""

from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

from app.schemas import BlockageType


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
