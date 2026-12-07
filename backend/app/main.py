"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import cleanups, drains, health, impact, optimise, rainfall, reports, simulate, zones
from app.config import get_settings
from app.db import SessionLocal, init_db
from app.seed.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        seed_database(db, force=False)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="DrainWatch AI API",
        version=settings.APP_VERSION,
        description="Heuristic flood-risk prioritisation and crew routing API.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(drains.router)
    app.include_router(reports.router)
    app.include_router(zones.router)
    app.include_router(rainfall.router)
    app.include_router(optimise.router)
    app.include_router(simulate.router)
    app.include_router(cleanups.router)
    app.include_router(impact.router)
    return app


app = create_app()
