"""Deterministic offline mock vision provider for tests and demo fallback."""

import hashlib

from app.schemas import BlockageType
from app.services.vision.base import SeverityResult, VisionProvider

_TYPES: list[BlockageType] = ["plastic", "mixed", "sediment", "vegetation", "plastic"]


class MockVisionProvider(VisionProvider):
    """Deterministic offline scorer keyed on SHA-256 of image bytes."""

    def score(self, image_bytes: bytes) -> SeverityResult:
        digest = hashlib.sha256(image_bytes or b"empty").digest()
        severity = float(45 + (digest[0] % 51))  # 45..95 deterministic range
        btype = _TYPES[digest[1] % len(_TYPES)]
        confidence = round(0.75 + (digest[2] % 21) / 100.0, 2)
        needs_review = confidence < 0.78
        return SeverityResult(
            severity=severity,
            blockage_type=btype,
            confidence=confidence,
            reason=f"MOCK scorer: detected {btype} blockage (severity {severity:.0f}/100).",
            needs_review=needs_review,
            raw={"provider": "mock", "sha256_prefix": digest[:4].hex()},
        )
