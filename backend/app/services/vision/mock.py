"""Precomputed demo fixtures; never presented as real visual inference."""

import hashlib
import json
from functools import lru_cache
from pathlib import Path

from app.services.vision.base import SeverityResult, VisionAssessment, VisionProvider

MANIFEST = Path(__file__).with_name("demo_scores.json")


@lru_cache(maxsize=1)
def load_demo_scores():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    samples = {
        key: VisionAssessment.model_validate(value) for key, value in data["samples"].items()
    }
    return samples, data["image_hashes"]


class MockVisionProvider(VisionProvider):
    """Replay registered photo hashes; otherwise choose a labelled demo fixture."""

    def score(self, image_bytes: bytes) -> SeverityResult:
        digest = hashlib.sha256(image_bytes).hexdigest()
        samples, hashes = load_demo_scores()
        matched = digest in hashes
        sample_id = hashes.get(digest, list(samples)[int(digest[:8], 16) % len(samples)])
        assessment = samples[sample_id]
        return SeverityResult(
            **assessment.model_dump(exclude={"level", "reason"}),
            reason="MOCK demo fixture, not image analysis: " + assessment.reason,
            raw={
                "provider": "mock",
                "image_sha256": digest,
                "sample_id": sample_id,
                "level": assessment.level,
                "precomputed_photo_match": matched,
            },
        )
