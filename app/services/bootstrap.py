from __future__ import annotations

import logging
from pathlib import Path

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine

logger = logging.getLogger(__name__)


def ensure_runtime_directories() -> None:
    settings = get_settings()
    for path in [settings.data_dir, settings.log_dir, settings.content_dir, settings.images_dir, settings.videos_dir]:
        Path(path).mkdir(parents=True, exist_ok=True)


def init_db() -> None:
    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized")
