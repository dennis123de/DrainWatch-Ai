"""Queries scoped to the active mock or real-data demo mode."""

from sqlalchemy import or_
from sqlalchemy.orm import Query, Session

from app.config import get_settings
from app.models import CleanupJob, Drain, Report


def query_visible_drains(db: Session) -> Query[Drain]:
    query = db.query(Drain)
    if get_settings().DEMO_MODE != "mock":
        query = query.filter(Drain.mock.is_(False))
    return query


def query_visible_cleanup_jobs(db: Session) -> Query[CleanupJob]:
    query = db.query(CleanupJob)
    if get_settings().DEMO_MODE != "mock":
        query = query.join(Drain).filter(Drain.mock.is_(False))
    return query


def query_visible_reports(db: Session) -> Query[Report]:
    query = db.query(Report)
    if get_settings().DEMO_MODE != "mock":
        query = query.outerjoin(Drain).filter(or_(Report.drain_id.is_(None), Drain.mock.is_(False)))
    return query
