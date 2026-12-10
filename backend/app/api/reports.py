"""Reports endpoints (photo upload, EXIF GPS, vision scoring, drain matching)."""

import asyncio
import json
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import Drain, Report
from app.schemas import ReportCreateOut, ReportOut
from app.services.data_scope import query_visible_drains, query_visible_reports
from app.services.matching import extract_exif_gps, haversine_km, resolve_coordinates
from app.services.rainfall import fetch_rainfall
from app.services.rate_limit import check_upload_rate_limit
from app.services.risk import compute_risk
from app.services.spam_detection import assess_report_authenticity, parse_spam_flags
from app.services.uploads import read_and_validate_image
from app.services.vision import get_vision_provider
from app.services.vision.base import VisionUnavailable

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _rank_map(drains: list[Drain], rain_24h_mm: float) -> dict[str, int]:
    scored = []
    for d in drains:
        eff = 0.0 if d.status == "cleared" else d.severity
        risk, _ = compute_risk(eff, d.criticality, rain_24h_mm)
        scored.append((d.id, risk))
    scored.sort(key=lambda x: x[1], reverse=True)
    return {did: idx + 1 for idx, (did, _) in enumerate(scored)}


@router.post(
    "",
    response_model=ReportCreateOut,
    responses={
        413: {"description": "Uploaded image exceeds the configured size limit."},
        415: {"description": "Uploaded file is not a valid image."},
        429: {"description": "Too many report uploads from this IP."},
        503: {"description": "Vision assessment unavailable; report was not saved."},
        504: {"description": "Analysis deadline exceeded; report was not saved."},
    },
)
async def create_report(
    request: Request,
    image: UploadFile = File(...),
    lat: float | None = Form(default=None),
    lon: float | None = Form(default=None),
    note: str | None = Form(default=None),
    reporter_id: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> ReportCreateOut:
    client_ip = request.client.host if request.client is not None else "unknown"
    retry_after = check_upload_rate_limit(client_ip)
    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail="Too many report uploads. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    settings = get_settings()
    raw_bytes = await read_and_validate_image(image, settings.UPLOAD_MAX_MB)

    exif_lat, exif_lon = extract_exif_gps(raw_bytes)
    try:
        use_lat, use_lon = resolve_coordinates(lat, lon, exif_lat, exif_lon)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        provider = get_vision_provider()
        # Workers never use this request's database session. Rainfall owns its own
        # cache session; both slow external operations run concurrently.
        async with asyncio.timeout(settings.REPORT_ANALYSIS_TIMEOUT_SECONDS):
            result, rain = await asyncio.gather(
                asyncio.to_thread(provider.score, raw_bytes),
                asyncio.to_thread(fetch_rainfall),
            )
    except VisionUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Analysis timed out; please retry") from exc

    # Use the same regional forecast and deterministic tie order as GET /api/drains.
    all_drains = query_visible_drains(db).order_by(Drain.id).all()
    ranks_before = _rank_map(all_drains, rain.total_24h_mm)

    nearest_drain: Drain | None = None
    best_dist_m = float("inf")
    for d in all_drains:
        dist_m = haversine_km(use_lat, use_lon, d.lat, d.lon) * 1000.0
        if dist_m <= settings.MATCH_RADIUS_M and dist_m < best_dist_m:
            best_dist_m = dist_m
            nearest_drain = d

    matched_drain_id = nearest_drain.id if nearest_drain else None
    authenticity = assess_report_authenticity(
        db,
        raw_bytes=raw_bytes,
        use_lat=use_lat,
        use_lon=use_lon,
        exif_lat=exif_lat,
        exif_lon=exif_lon,
        matched_drain_id=matched_drain_id,
        reporter_id=reporter_id,
        client_ip=client_ip,
        gps_mismatch_m=settings.GPS_MISMATCH_M,
        dhash_max_distance=settings.DHASH_MAX_DISTANCE,
    )

    report_id = f"RPT-{uuid.uuid4().hex[:24].upper()}"
    now = datetime.now(UTC)
    needs_review = result.needs_review or nearest_drain is None or authenticity.suspicious

    report = Report(
        id=report_id,
        drain_id=matched_drain_id,
        lat=use_lat,
        lon=use_lon,
        exif_lat=exif_lat,
        exif_lon=exif_lon,
        note=note,
        severity=result.severity,
        blockage_type=result.blockage_type,
        confidence=result.confidence,
        reason=result.reason,
        raw_ai_output=json.dumps(result.raw),
        needs_review=needs_review,
        image_sha256=authenticity.image_sha256,
        image_dhash=authenticity.image_dhash,
        reporter_key=authenticity.reporter_key,
        duplicate_of_report_id=authenticity.duplicate_of_report_id,
        is_duplicate=authenticity.is_duplicate,
        suspicious=authenticity.suspicious,
        spam_flags=json.dumps(authenticity.spam_flags),
        created_at=now,
    )
    db.add(report)

    rank_before = ranks_before.get(nearest_drain.id) if nearest_drain else None
    new_risk = 0.0
    rank_after = None

    should_update_drain = (
        nearest_drain is not None
        and not needs_review
        and not authenticity.is_duplicate
    )
    if should_update_drain and nearest_drain is not None:
        nearest_drain.severity = result.severity
        nearest_drain.blockage_type = result.blockage_type
        nearest_drain.confidence = result.confidence
        nearest_drain.status = "reported"
        nearest_drain.last_report_at = now
        ranks_after = _rank_map(all_drains, rain.total_24h_mm)
        rank_after = ranks_after.get(nearest_drain.id)
        new_risk, _ = compute_risk(
            nearest_drain.severity, nearest_drain.criticality, rain.total_24h_mm
        )
    else:
        if nearest_drain:
            effective = 0.0 if nearest_drain.status == "cleared" else nearest_drain.severity
            new_risk, _ = compute_risk(effective, nearest_drain.criticality, rain.total_24h_mm)
            rank_after = rank_before
        else:
            new_risk, _ = compute_risk(result.severity, 0.5, rain.total_24h_mm)

    # Persist the observation and the drain update in one transaction.
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return ReportCreateOut(
        report_id=report_id,
        drain_id=matched_drain_id,
        severity=result.severity,
        blockage_type=result.blockage_type,
        confidence=result.confidence,
        reason=result.reason,
        needs_review=report.needs_review,
        new_risk=new_risk,
        rank_before=rank_before,
        rank_after=rank_after,
        is_duplicate=authenticity.is_duplicate,
        duplicate_of_report_id=authenticity.duplicate_of_report_id,
        suspicious=authenticity.suspicious,
        spam_flags=authenticity.spam_flags,
        reporter_reputation=authenticity.reporter_reputation,
        mock=result.raw.get("provider") == "mock",
    )


def to_report_out(r: Report) -> ReportOut:
    """Map a Report ORM row to the API schema."""
    return ReportOut(
        id=r.id,
        drain_id=r.drain_id,
        lat=r.lat,
        lon=r.lon,
        note=r.note,
        severity=r.severity,
        blockage_type=r.blockage_type,  # type: ignore[arg-type]
        confidence=r.confidence,
        reason=r.reason,
        needs_review=r.needs_review,
        is_duplicate=bool(r.is_duplicate),
        duplicate_of_report_id=r.duplicate_of_report_id,
        suspicious=bool(r.suspicious),
        spam_flags=parse_spam_flags(r.spam_flags),
        created_at=r.created_at,
    )


@router.get("", response_model=list[ReportOut])
def list_reports(
    drain_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[ReportOut]:
    query = query_visible_reports(db)
    if drain_id:
        query = query.filter(Report.drain_id == drain_id)
    rows = query.order_by(Report.created_at.desc()).limit(100).all()
    return [to_report_out(r) for r in rows]
