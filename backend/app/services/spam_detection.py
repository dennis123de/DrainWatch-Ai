"""Duplicate image, GPS consistency, and reporter reputation checks (STR-02)."""

import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from io import BytesIO

from PIL import Image, ImageOps
from sqlalchemy.orm import Session

from app.models import Report
from app.services.data_scope import query_visible_reports
from app.services.matching import haversine_km


def compute_image_dhash(image_bytes: bytes) -> str:
    """Compute a 64-bit perceptual difference hash (16 hex chars)."""
    with Image.open(BytesIO(image_bytes)) as img:
        gray = ImageOps.exif_transpose(img).convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        pixels = gray.tobytes()
    bits = 0
    for row in range(8):
        offset = row * 9
        for col in range(8):
            bits = (bits << 1) | int(pixels[offset + col] > pixels[offset + col + 1])
    return f"{bits:016x}"


def dhash_hamming_distance(first_hex: str, second_hex: str) -> int:
    """Return Hamming distance between two 64-bit hex dhashes."""
    return (int(first_hex, 16) ^ int(second_hex, 16)).bit_count()


def normalize_reporter_key(reporter_id: str | None, client_ip: str) -> str:
    """Derive a privacy-preserving reporter key without storing raw IP addresses."""
    if reporter_id and reporter_id.strip():
        return f"id:{reporter_id.strip()[:48]}"
    digest = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()[:16]
    return f"ip:{digest}"


@dataclass
class AuthenticityResult:
    image_sha256: str
    image_dhash: str
    reporter_key: str
    is_duplicate: bool = False
    duplicate_of_report_id: str | None = None
    suspicious: bool = False
    spam_flags: list[str] = field(default_factory=list)
    reporter_reputation: float = 1.0


def parse_spam_flags(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        return [str(item) for item in parsed] if isinstance(parsed, list) else []
    except ValueError:
        return []


def assess_report_authenticity(
    db: Session,
    *,
    raw_bytes: bytes,
    use_lat: float,
    use_lon: float,
    exif_lat: float | None,
    exif_lon: float | None,
    matched_drain_id: str | None,
    reporter_id: str | None,
    client_ip: str,
    gps_mismatch_m: float = 500.0,
    dhash_max_distance: int = 6,
) -> AuthenticityResult:
    """Check for duplicate photos, GPS inconsistencies, and repeat-spam patterns."""
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    dhash = compute_image_dhash(raw_bytes)
    reporter_key = normalize_reporter_key(reporter_id, client_ip)
    flags: list[str] = []
    duplicate_of: str | None = None
    is_duplicate = False
    suspicious = False

    # 1. GPS consistency between EXIF metadata and submitted manual coordinates.
    if exif_lat is not None and exif_lon is not None:
        exif_manual_m = haversine_km(use_lat, use_lon, exif_lat, exif_lon) * 1000.0
        if exif_manual_m > gps_mismatch_m:
            flags.append("exif_manual_gps_mismatch")
            suspicious = True

    # 2. Duplicate / recycled photo detection across recent visible reports.
    recent_reports = (
        query_visible_reports(db).order_by(Report.created_at.desc()).limit(200).all()
    )
    non_flat_dhash = dhash != "0000000000000000"
    for prior in recent_reports:
        exact_match = bool(prior.image_sha256 and prior.image_sha256 == sha256)
        perceptual_match = (
            non_flat_dhash
            and bool(prior.image_dhash)
            and prior.image_dhash != "0000000000000000"
            and dhash_hamming_distance(dhash, prior.image_dhash) <= dhash_max_distance
        )
        if not (exact_match or perceptual_match):
            continue

        is_duplicate = True
        duplicate_of = prior.duplicate_of_report_id or prior.id
        dist_from_prior_m = haversine_km(use_lat, use_lon, prior.lat, prior.lon) * 1000.0
        same_drain = matched_drain_id is not None and prior.drain_id == matched_drain_id
        if same_drain or dist_from_prior_m <= gps_mismatch_m:
            flags.append("duplicate_photo_merged")
        else:
            flags.append("recycled_image_far_location")
            suspicious = True
        break

    # 3. Reporter reputation & burst check (privacy-preserving key).
    prior_by_reporter = [r for r in recent_reports if r.reporter_key == reporter_key]
    prior_suspicious = sum(1 for r in prior_by_reporter if r.suspicious)
    prior_duplicates = sum(1 for r in prior_by_reporter if r.is_duplicate)
    cutoff = datetime.now(UTC) - timedelta(minutes=10)
    recent_burst = 0
    for r in prior_by_reporter:
        ts = r.created_at
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=UTC)
        if ts >= cutoff:
            recent_burst += 1

    reputation = max(0.1, round(1.0 - 0.3 * prior_suspicious - 0.1 * prior_duplicates, 2))
    if prior_suspicious >= 2 or recent_burst >= 5:
        flags.append("low_reporter_reputation")
        suspicious = True

    return AuthenticityResult(
        image_sha256=sha256,
        image_dhash=dhash,
        reporter_key=reporter_key,
        is_duplicate=is_duplicate,
        duplicate_of_report_id=duplicate_of,
        suspicious=suspicious,
        spam_flags=flags,
        reporter_reputation=reputation,
    )
