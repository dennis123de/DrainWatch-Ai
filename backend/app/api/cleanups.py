"""Cleanup jobs endpoints."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import CleanupJob, Drain
from app.schemas import CleanupCreateIn, CleanupOut
from app.services.data_scope import query_visible_cleanup_jobs, query_visible_drains

router = APIRouter(prefix="/api/cleanups", tags=["cleanups"])


@router.post("", response_model=CleanupOut)
def create_cleanup(body: CleanupCreateIn, db: Session = Depends(get_db)) -> CleanupOut:
    drain = query_visible_drains(db).filter(Drain.id == body.drain_id).first()
    if not drain:
        raise HTTPException(status_code=404, detail="Drain not found")

    job = CleanupJob(
        id=f"CLN-{uuid.uuid4().hex[:8].upper()}",
        drain_id=drain.id,
        crew_name=body.crew,
        status="scheduled",
        verified=False,
    )
    drain.status = "scheduled"
    db.add(job)
    db.commit()
    db.refresh(job)
    return CleanupOut(
        id=job.id,
        drain_id=job.drain_id,
        crew_name=job.crew_name,
        status=job.status,
        verified=job.verified,
        created_at=job.created_at,
        completed_at=job.completed_at,
    )


@router.patch("/{cleanup_id}/complete", response_model=CleanupOut)
async def complete_cleanup(
    cleanup_id: str,
    after_image: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
) -> CleanupOut:
    job = query_visible_cleanup_jobs(db).filter(CleanupJob.id == cleanup_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Cleanup job not found")

    job.status = "completed"
    job.completed_at = datetime.now(UTC)
    job.verified = after_image is not None

    drain = query_visible_drains(db).filter(Drain.id == job.drain_id).first()
    if drain:
        drain.status = "cleared"

    db.commit()
    db.refresh(job)
    return CleanupOut(
        id=job.id,
        drain_id=job.drain_id,
        crew_name=job.crew_name,
        status=job.status,
        verified=job.verified,
        created_at=job.created_at,
        completed_at=job.completed_at,
    )
