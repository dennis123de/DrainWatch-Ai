"""Cleanup jobs and before/after verification endpoints."""

import asyncio
import json
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import CleanupJob, Drain, Report
from app.schemas import CleanupCreateIn, CleanupOut
from app.services.data_scope import (
    query_visible_cleanup_jobs,
    query_visible_drains,
    query_visible_reports,
)
from app.services.pdf_report import build_cleanup_report_pdf
from app.services.rainfall import fetch_rainfall
from app.services.risk import compute_risk
from app.services.uploads import read_and_validate_image
from app.services.vision import get_vision_provider
from app.services.vision.base import VisionUnavailable

router = APIRouter(prefix="/api/cleanups", tags=["cleanups"])

CLEAR_SEVERITY_MAX = 15.0
MIN_VERIFY_CONFIDENCE = 0.7


def _to_cleanup_out(
    job: CleanupJob,
    *,
    needs_review: bool | None = None,
    after_severity: float | None = None,
    after_blockage_type: str | None = None,
    after_confidence: float | None = None,
    after_reason: str | None = None,
    new_risk: float | None = None,
    mock: bool = False,
) -> CleanupOut:
    return CleanupOut(
        id=job.id,
        drain_id=job.drain_id,
        crew_name=job.crew_name,
        status=job.status,
        verified=job.verified,
        created_at=job.created_at,
        completed_at=job.completed_at,
        before_report_id=job.before_report_id,
        after_report_id=job.after_report_id,
        needs_review=job.status == "needs_review" if needs_review is None else needs_review,
        after_severity=after_severity,
        after_blockage_type=after_blockage_type,  # type: ignore[arg-type]
        after_confidence=after_confidence,
        after_reason=after_reason,
        new_risk=new_risk,
        mock=mock,
    )


@router.get("", response_model=list[CleanupOut])
def list_cleanups(
    drain_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[CleanupOut]:
    query = query_visible_cleanup_jobs(db)
    if drain_id:
        query = query.filter(CleanupJob.drain_id == drain_id)
    jobs = query.order_by(CleanupJob.created_at.desc()).limit(100).all()
    return [_to_cleanup_out(job) for job in jobs]


@router.get("/report.pdf")
def download_cleanup_report_pdf(db: Session = Depends(get_db)) -> Response:
    drains = query_visible_drains(db).order_by(Drain.id).all()
    jobs = query_visible_cleanup_jobs(db).order_by(CleanupJob.created_at.desc()).limit(100).all()
    pdf_bytes = build_cleanup_report_pdf(
        drains,
        jobs,
        demo_mode=get_settings().DEMO_MODE,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="drainwatch-cleanup-report.pdf"'},
    )


@router.post("", response_model=CleanupOut)
def create_cleanup(body: CleanupCreateIn, db: Session = Depends(get_db)) -> CleanupOut:
    drain = query_visible_drains(db).filter(Drain.id == body.drain_id).first()
    if not drain:
        raise HTTPException(status_code=404, detail="Drain not found")

    latest_report = (
        query_visible_reports(db)
        .filter(Report.drain_id == drain.id)
        .order_by(Report.created_at.desc())
        .first()
    )

    job = CleanupJob(
        id=f"CLN-{uuid.uuid4().hex[:8].upper()}",
        drain_id=drain.id,
        crew_name=body.crew,
        status="scheduled",
        before_report_id=latest_report.id if latest_report else None,
        verified=False,
    )
    drain.status = "scheduled"
    db.add(job)
    db.commit()
    db.refresh(job)
    return _to_cleanup_out(job)


@router.patch(
    "/{cleanup_id}/complete",
    response_model=CleanupOut,
    responses={
        413: {"description": "Uploaded image exceeds the configured size limit."},
        415: {"description": "Uploaded file is not a valid image."},
        503: {"description": "Vision assessment unavailable; cleanup was not verified."},
        504: {"description": "Analysis deadline exceeded; cleanup was not verified."},
    },
)
async def complete_cleanup(
    cleanup_id: str,
    after_image: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
) -> CleanupOut:
    job = query_visible_cleanup_jobs(db).filter(CleanupJob.id == cleanup_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Cleanup job not found")

    drain = query_visible_drains(db).filter(Drain.id == job.drain_id).first()
    if not drain:
        raise HTTPException(status_code=404, detail="Drain not found")

    now = datetime.now(UTC)

    if after_image is None:
        job.status = "completed"
        job.completed_at = now
        job.verified = False
        drain.status = "cleared"
        db.commit()
        db.refresh(job)
        return _to_cleanup_out(job, needs_review=False, new_risk=0.0)

    settings = get_settings()
    raw_bytes = await read_and_validate_image(after_image, settings.UPLOAD_MAX_MB)

    try:
        provider = get_vision_provider()
        async with asyncio.timeout(settings.REPORT_ANALYSIS_TIMEOUT_SECONDS):
            result, rain = await asyncio.gather(
                asyncio.to_thread(provider.score, raw_bytes),
                asyncio.to_thread(fetch_rainfall, drain.lat, drain.lon),
            )
    except VisionUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Verification timed out; please retry") from exc

    is_low_confidence = result.needs_review or result.confidence < MIN_VERIFY_CONFIDENCE
    is_clear = (not is_low_confidence) and result.severity <= CLEAR_SEVERITY_MAX

    after_report = Report(
        id=f"RPT-{uuid.uuid4().hex[:24].upper()}",
        drain_id=drain.id,
        lat=drain.lat,
        lon=drain.lon,
        note=f"After-cleanup verification for {job.id}",
        severity=result.severity,
        blockage_type=result.blockage_type,
        confidence=result.confidence,
        reason=result.reason,
        raw_ai_output=json.dumps(result.raw),
        needs_review=not is_clear,
        created_at=now,
    )
    db.add(after_report)
    job.after_report_id = after_report.id

    if is_clear:
        job.status = "completed"
        job.completed_at = now
        job.verified = True
        drain.status = "cleared"
        drain.severity = result.severity
        drain.blockage_type = result.blockage_type
        drain.confidence = result.confidence
        drain.last_report_at = now
        new_risk = 0.0
    else:
        job.status = "needs_review"
        job.completed_at = None
        job.verified = False
        drain.status = "unverified"
        if not is_low_confidence:
            drain.severity = result.severity
            drain.blockage_type = result.blockage_type
            drain.confidence = result.confidence
            drain.last_report_at = now
        new_risk, _ = compute_risk(drain.severity, drain.criticality, rain.total_24h_mm)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(job)

    return _to_cleanup_out(
        job,
        needs_review=not is_clear,
        after_severity=result.severity,
        after_blockage_type=result.blockage_type,
        after_confidence=result.confidence,
        after_reason=result.reason,
        new_risk=new_risk,
        mock=result.raw.get("provider") == "mock",
    )
