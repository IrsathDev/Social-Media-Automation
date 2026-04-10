from __future__ import annotations

import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.core.logging_config import setup_logging
from app.routes import router
from app.services.bootstrap import ensure_runtime_directories, init_db
from app.services.scheduler_service import SchedulerService

setup_logging()
logger = logging.getLogger(__name__)
settings = get_settings()
scheduler_service = SchedulerService()

from pathlib import Path
Path("app/static").mkdir(parents=True, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_runtime_directories()
    init_db()
    scheduler_service.start()
    app.state.scheduler = scheduler_service
    logger.info("Application started")
    try:
        yield
    finally:
        scheduler_service.stop()
        logger.info("Application stopped")


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(router)

# Static mount is optional; safe even if directory is empty
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/health", response_class=HTMLResponse)
def health() -> str:
    return "ok"
