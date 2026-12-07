"""Stub evaluation runner for drain severity scoring (AI-02)."""

import argparse
import csv
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Run vision evaluation against labels.csv")
    parser.add_argument("--labels", type=Path, default=Path(__file__).parent / "labels.csv")
    args = parser.parse_args()

    if not args.labels.exists():
        raise SystemExit(f"Labels file not found: {args.labels}")

    with args.labels.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    mock_count = sum(1 for r in rows if r.get("mock", "").lower() == "true")
    print(f"Loaded {len(rows)} rows from {args.labels} ({mock_count} mock/placeholder rows).")
    print("TODO (AI-02): load images from local folder, call VisionProvider.score(), compute confusion matrix.")


if __name__ == "__main__":
    main()
