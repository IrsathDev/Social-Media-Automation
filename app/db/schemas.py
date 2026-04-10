from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


PostStatusLiteral = Literal["scheduled", "processing", "posted", "failed", "cancelled"]


class PostAttemptRead(BaseModel):
    id: int
    platform: str
    success: bool
    url: str | None = None
    error: str | None = None
    response_json: dict[str, Any] | None = None
    duration_ms: int | None = None
    attempt_no: int
    created_at: datetime

    model_config = {"from_attributes": True}


class PostBase(BaseModel):
    post_id: str | None = None
    title: str | None = None
    platforms: list[str] = Field(default_factory=list)
    post_type: str = "text"
    caption: str = ""
    hashtags: str = ""
    media_path: str | None = None
    scheduled_datetime: datetime
    status: PostStatusLiteral = "scheduled"
    max_retries: int = 3

    @field_validator("platforms")
    @classmethod
    def normalize_platforms(cls, value: list[str]) -> list[str]:
        return [p.strip().lower() for p in value if p and p.strip()]


class PostCreate(PostBase):
    pass


class PostUpdate(BaseModel):
    title: str | None = None
    platforms: list[str] | None = None
    post_type: str | None = None
    caption: str | None = None
    hashtags: str | None = None
    media_path: str | None = None
    scheduled_datetime: datetime | None = None
    posted: bool | None = None
    status: PostStatusLiteral | None = None
    max_retries: int | None = None
    post_urls: dict[str, Any] | None = None
    platform_results: dict[str, Any] | None = None
    published_platforms: list[str] | None = None
    failed_platforms: list[str] | None = None
    last_error: str | None = None
    retry_count: int | None = None
    next_retry_at: datetime | None = None
    posted_at: datetime | None = None


class PostRead(PostBase):
    id: int
    posted: bool
    post_urls: dict[str, Any]
    platform_results: dict[str, Any]
    published_platforms: list[str]
    failed_platforms: list[str]
    last_error: str | None = None
    retry_count: int
    next_retry_at: datetime | None = None
    last_attempt_at: datetime | None = None
    posted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    attempts: list[PostAttemptRead] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class PostListItem(BaseModel):
    id: int
    post_id: str
    title: str | None = None
    platforms: list[str]
    post_type: str
    scheduled_datetime: datetime
    posted: bool
    status: str
    retry_count: int
    last_error: str | None = None
    posted_at: datetime | None = None

    model_config = {"from_attributes": True}


class TriggerResponse(BaseModel):
    success: bool
    post_id: str
    message: str
    result: dict[str, Any] | None = None
