from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.ext.mutable import MutableDict, MutableList
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class PostStatus(str, enum.Enum):
    scheduled = "scheduled"
    processing = "processing"
    posted = "posted"
    failed = "failed"
    cancelled = "cancelled"


class PostAttempt(Base):
    __tablename__ = "post_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), index=True)

    platform: Mapped[str] = mapped_column(String(32))
    success: Mapped[bool] = mapped_column(Boolean, default=False)

    url: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)

    response_json: Mapped[dict[str, Any] | None] = mapped_column(MutableDict.as_mutable(JSON))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    attempt_no: Mapped[int] = mapped_column(Integer, default=1)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    post = relationship("Post", back_populates="attempts")


class Post(Base):
    __tablename__ = "posts"

    __table_args__ = (
        UniqueConstraint("post_id", name="uq_posts_post_id"),
        UniqueConstraint("source_hash", name="uq_posts_source_hash"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    post_id: Mapped[str] = mapped_column(String(64), nullable=False)
    source_hash: Mapped[str | None] = mapped_column(String(64))
    source_row_number: Mapped[int | None] = mapped_column(Integer)

    title: Mapped[str | None] = mapped_column(String(255))

    platforms: Mapped[list[str]] = mapped_column(MutableList.as_mutable(JSON), default=list)
    post_type: Mapped[str] = mapped_column(String(32), default="text")

    caption: Mapped[str] = mapped_column(Text, default="")
    hashtags: Mapped[str] = mapped_column(Text, default="")
    media_path: Mapped[str | None] = mapped_column(Text)

    scheduled_datetime: Mapped[datetime] = mapped_column(DateTime, index=True)

    posted: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(32), default=PostStatus.scheduled.value)

    post_urls: Mapped[dict[str, Any]] = mapped_column(MutableDict.as_mutable(JSON), default=dict)
    platform_results: Mapped[dict[str, Any]] = mapped_column(MutableDict.as_mutable(JSON), default=dict)

    published_platforms: Mapped[list[str]] = mapped_column(MutableList.as_mutable(JSON), default=list)
    failed_platforms: Mapped[list[str]] = mapped_column(MutableList.as_mutable(JSON), default=list)

    last_error: Mapped[str | None] = mapped_column(Text)

    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)

    next_retry_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    attempts = relationship(
        "PostAttempt",
        back_populates="post",
        cascade="all, delete-orphan",
    )