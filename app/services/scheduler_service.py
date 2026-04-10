from __future__ import annotations

import logging
from contextlib import suppress
from threading import Lock
from typing import Callable

from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.post_service import PostService

logger = logging.getLogger(__name__)


class SchedulerService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.scheduler = BackgroundScheduler(
            timezone=self.settings.timezone,
            executors={"default": ThreadPoolExecutor(max_workers=4)},
            job_defaults={
                "coalesce": True,
                "max_instances": 1,
                "misfire_grace_time": 120,
            },
        )
        self.post_service = PostService()
        self._lock = Lock()
        self._started = False

    def start(self) -> None:
        if self._started:
            return
        self.scheduler.add_job(
            self._run_due_posts,
            trigger="interval",
            seconds=self.settings.scheduler_interval_seconds,
            id="process_due_posts",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
            misfire_grace_time=120,
        )
        self.scheduler.start()
        self._started = True
        logger.info("Scheduler started with interval=%ss", self.settings.scheduler_interval_seconds)

    def stop(self) -> None:
        if not self._started:
            return
        with suppress(Exception):
            self.scheduler.shutdown(wait=False)
        self._started = False
        logger.info("Scheduler stopped")

    def _run_due_posts(self) -> None:
        if not self._lock.acquire(blocking=False):
            logger.debug("Scheduler tick skipped because a previous run is still active")
            return

        db: Session = SessionLocal()
        try:
            result = self.post_service.process_due_posts(db)
            logger.info("Processed due posts: %s", result.get("count", 0))
        except Exception:
            logger.exception("Error while processing due posts")
        finally:
            db.close()
            self._lock.release()
