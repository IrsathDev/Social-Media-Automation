from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timedelta, timezone
from time import perf_counter
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db import crud
from app.db.models import Post, PostStatus, utcnow
from app.db.schemas import PostCreate, PostUpdate
from app.handlers.base import PlatformPostContext
from app.platform_handlers import PlatformHandlerFactory

logger = logging.getLogger(__name__)


def _to_naive_utc(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _normalize_platforms(platforms: list[str]) -> list[str]:
    normalized = []
    for item in platforms:
        value = item.strip().lower()
        if value and value not in normalized:
            normalized.append(value)
    return normalized


def compute_source_hash(row: dict[str, str]) -> str:
    canonical = json.dumps(row, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class PostService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.handler_factory = PlatformHandlerFactory()

    def process_post(self, db: Session, post: Post, manual: bool = False) -> dict:
        start = perf_counter()
        now = utcnow()

        post.last_attempt_at = now
        post.status = PostStatus.processing.value

        db.add(post)
        db.commit()
        db.refresh(post)

        selected_platforms = _normalize_platforms(post.platforms)

        results = dict(post.platform_results or {})
        published = list(post.published_platforms or [])
        failed = list(post.failed_platforms or [])

        any_failure = False
        success_count = 0

        try:
            for platform in selected_platforms:
                existing = results.get(platform, {})
                if existing.get("success") and existing.get("url"):
                    continue

                context = PlatformPostContext(
                    platform=platform,
                    caption=post.caption,
                    hashtags=post.hashtags,
                    media_path=post.media_path,
                    post_type=post.post_type,
                    title=post.title,
                    post_id=post.post_id,
                )

                handler = self.handler_factory.get(platform)

                attempt_started = perf_counter()
                try:
                    result = handler.post(context)
                except Exception as exc:
                    result = {
                        "platform": platform,
                        "success": False,
                        "url": None,
                        "error": str(exc),
                        "raw_response": None,
                    }

                duration_ms = int((perf_counter() - attempt_started) * 1000)

                result.setdefault("platform", platform)
                result.setdefault("success", False)
                result.setdefault("url", None)
                result.setdefault("error", None)
                result.setdefault("raw_response", None)
                result["duration_ms"] = duration_ms

                results[platform] = result

                crud.add_attempt(
                    db=db,
                    post=post,
                    platform=platform,
                    success=result["success"],
                    url=result["url"],
                    error=result["error"],
                    response_json=result.get("raw_response"),
                    duration_ms=duration_ms,
                    attempt_no=post.retry_count + 1,
                )

                if result["success"]:
                    success_count += 1
                    if platform not in published:
                        published.append(platform)
                    if platform in failed:
                        failed.remove(platform)
                    if result["url"]:
                        post.post_urls[platform] = result["url"]
                else:
                    any_failure = True
                    if platform not in failed:
                        failed.append(platform)
                    post.last_error = result["error"]

            post.platform_results = results
            post.published_platforms = published
            post.failed_platforms = failed
            post.retry_count += 1 if any_failure else 0

            if success_count == len(selected_platforms) and selected_platforms:
                post.posted = True
                post.status = PostStatus.posted.value
                post.posted_at = utcnow()
                post.next_retry_at = None
                post.last_error = None
            else:
                if post.retry_count >= post.max_retries:
                    post.status = PostStatus.failed.value
                    post.next_retry_at = None
                else:
                    backoff = self.settings.retry_base_seconds * (2 ** (post.retry_count - 1))
                    post.next_retry_at = utcnow() + timedelta(seconds=backoff)
                    post.status = PostStatus.failed.value

            db.add(post)
            db.commit()
            db.refresh(post)

            return {"success": post.posted, "post_id": post.post_id}

        except Exception as e:
            logger.exception("Processing failed")
            post.status = PostStatus.failed.value
            post.last_error = str(e)
            db.commit()

            return {"success": False, "error": str(e)}

    # =========================
    # PROCESS SINGLE POST
    # =========================
    def process_post(self, db: Session | None, post: Post, manual: bool = False) -> dict:
        db = db or self.db
        if db is None:
            raise ValueError("Database session is required")

        start = perf_counter()
        now = utcnow()

        post.last_attempt_at = now
        post.status = PostStatus.processing.value

        db.add(post)
        db.commit()
        db.refresh(post)

        selected_platforms = _normalize_platforms(post.platforms)
        results = dict(post.platform_results or {})
        published = list(post.published_platforms or [])
        failed = list(post.failed_platforms or [])

        any_failure = False
        success_count = 0

        try:
            for platform in selected_platforms:
                context = PlatformPostContext(
                    platform=platform,
                    caption=post.caption,
                    hashtags=post.hashtags,
                    media_path=post.media_path,
                    post_type=post.post_type,
                    title=post.title,
                    post_id=post.post_id,
                )

                handler = self.handler_factory.get(platform)

                attempt_started = perf_counter()

                try:
                    result = handler.post(context)
                except Exception as exc:
                    result = {
                        "platform": platform,
                        "success": False,
                        "url": None,
                        "error": str(exc),
                        "raw_response": None,
                    }

                duration_ms = int((perf_counter() - attempt_started) * 1000)

                result["duration_ms"] = duration_ms
                results[platform] = result

                crud.add_attempt(
                    db,
                    post,
                    platform=platform,
                    success=bool(result["success"]),
                    url=result.get("url"),
                    error=result.get("error"),
                )

                if result["success"]:
                    success_count += 1
                    published.append(platform)
                    if result.get("url"):
                        post.post_urls[platform] = result["url"]
                else:
                    any_failure = True
                    failed.append(platform)
                    post.last_error = result.get("error")

            # =========================
            # FINAL STATUS
            # =========================
            post.platform_results = results
            post.published_platforms = list(set(published))
            post.failed_platforms = list(set(failed))

            if success_count == len(selected_platforms):
                post.posted = True
                post.status = PostStatus.posted.value
                post.posted_at = utcnow()
                post.next_retry_at = None
                post.last_error = None
            else:
                post.retry_count += 1

                if post.retry_count >= post.max_retries:
                    post.status = PostStatus.failed.value
                    post.next_retry_at = None
                else:
                    backoff = self.settings.retry_base_seconds * (2 ** (post.retry_count - 1))
                    post.next_retry_at = utcnow() + timedelta(seconds=backoff)
                    post.status = PostStatus.failed.value

            db.add(post)
            db.commit()
            db.refresh(post)

            return {
                "success": post.posted,
                "post_id": post.post_id,
                "status": post.status,
                "results": results,
            }

        except Exception as exc:
            logger.exception("Post processing failed")

            post.status = PostStatus.failed.value
            post.retry_count += 1
            post.last_error = str(exc)

            db.commit()

            return {
                "success": False,
                "error": str(exc),
            }

    # =========================
    # PROCESS DUE POSTS
    # =========================
    def process_due_posts(self, db: Session) -> dict:
        now = utcnow()

        due = crud.due_posts(
            db,
            now,
            batch_size=self.settings.scheduler_batch_size,
        )

        results = []

        for post in due:
            results.append(self.process_post(db, post))

        return {
            "count": len(results),
            "items": results,
        }

    # =========================
    # MANUAL TRIGGER
    # =========================
    def trigger_post_by_id(self, db: Session, post_id: int) -> dict:
        post = crud.get_post_by_id(db, post_id)

        if not post:
            return {"success": False, "message": "Post not found"}

        return self.process_post(db, post, manual=True)