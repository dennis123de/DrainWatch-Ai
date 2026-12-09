"""Register a private demo photo by hash; never copy its bytes into the repository.

Usage: python scripts/register_demo_photo.py PHOTO RESULT_JSON --id FIELD-001
RESULT_JSON must contain the VisionAssessment fields, including the four-level rubric.
"""

import argparse
import hashlib
import json
from pathlib import Path

from app.services.vision.base import VisionAssessment
from app.services.vision.mock import MANIFEST


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photo", type=Path)
    parser.add_argument("result", type=Path)
    parser.add_argument("--id", required=True)
    args = parser.parse_args()
    assessment = VisionAssessment.model_validate_json(
        args.result.read_text(encoding="utf-8")
    )
    digest = hashlib.sha256(args.photo.read_bytes()).hexdigest()
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.id in data["samples"] or digest in data["image_hashes"]:
        parser.error(
            "Photo hash or sample ID already exists; use a unique photo and ID"
        )
    data["samples"][args.id] = assessment.model_dump()
    data["image_hashes"][digest] = args.id
    MANIFEST.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Registered {args.id}: hash and score only; no photo bytes or GPS copied.")


if __name__ == "__main__":
    main()
