"""Explicit live Gemini acceptance check; sends supplied photos, never saves them."""

import argparse
import statistics
import time
from pathlib import Path

from app.config import get_settings
from app.services.vision.base import VisionUnavailable
from app.services.vision.provider import GeminiVisionProvider


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", type=Path)
    parser.add_argument("--runs", type=int, default=20)
    args = parser.parse_args()
    if args.runs < 20:
        parser.error("Use at least 20 runs for the acceptance check")
    settings = get_settings()
    if settings.VISION_PROVIDER != "gemini" or settings.DEMO_MODE == "mock":
        parser.error("Set VISION_PROVIDER=gemini and DEMO_MODE=live")
    if not settings.VISION_API_KEY.strip():
        parser.error("Set VISION_API_KEY in the local .env")
    paths = sorted(
        p
        for p in args.photos.iterdir()
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    )
    if not paths:
        parser.error("No photos found")
    durations = []
    for index in range(args.runs):
        image = paths[index % len(paths)].read_bytes()
        # Fresh instance deliberately excludes cache hits from latency measurement.
        scorer = GeminiVisionProvider(
            settings.VISION_API_KEY,
            settings.VISION_MODEL,
            settings.VISION_TIMEOUT_SECONDS,
            settings.VISION_MAX_RETRIES,
            settings.VISION_MAX_IMAGE_EDGE,
        )
        start = time.perf_counter()
        try:
            scorer.score(image)
        except VisionUnavailable:
            print(f"Run {index + 1}: failed (no valid provider assessment)")
            continue
        durations.append(time.perf_counter() - start)
    median = statistics.median(durations) if durations else float("inf")
    print(
        f"Valid results: {len(durations)}/{args.runs}; median uncached seconds: {median:.3f}"
    )
    raise SystemExit(0 if len(durations) == args.runs and median < 5 else 1)


if __name__ == "__main__":
    main()
