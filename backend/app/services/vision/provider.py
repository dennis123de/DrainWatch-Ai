"""Real vision provider stub and factory."""

from app.config import get_settings
from app.services.vision.base import SeverityResult, VisionProvider
from app.services.vision.mock import MockVisionProvider


class ExternalVisionProviderStub(VisionProvider):
    """Stub for an external LLM/vision API provider (implemented in AI-01)."""

    def __init__(self, provider_name: str, api_key: str) -> None:
        self.provider_name = provider_name
        self.api_key = api_key

    def score(self, image_bytes: bytes) -> SeverityResult:
        if not self.api_key:
            # Safe fallback to mock when no key is configured
            return MockVisionProvider().score(image_bytes)
        # TODO (AI-01): resize image, call external vision API with JSON schema + retries
        return MockVisionProvider().score(image_bytes)


def get_vision_provider() -> VisionProvider:
    settings = get_settings()
    if settings.VISION_PROVIDER == "mock" or settings.DEMO_MODE == "mock":
        return MockVisionProvider()
    return ExternalVisionProviderStub(settings.VISION_PROVIDER, settings.VISION_API_KEY)
