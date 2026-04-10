from datetime import datetime
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select, desc

from app.db.models import Post, PostAttempt, PostStatus


# =========================
# CREATE
# =========================
def create_post(db: Session, post: Post) -> Post:
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


# =========================
# READ
# =========================
def get_posts(db: Session):
    stmt = (
        select(Post)
        .options(selectinload(Post.attempts))
        .order_by(desc(Post.scheduled_datetime))
    )
    return list(db.scalars(stmt).all())


# ✅ MAIN FUNCTION (STANDARD)
def get_post(db: Session, post_id: int):
    return db.get(Post, post_id)


# ✅ ADD THIS (FOR COMPATIBILITY WITH YOUR ROUTES)
def get_post_by_id(db: Session, post_id: int):
    return db.get(Post, post_id)


def get_post_history(db: Session):
    stmt = (
        select(Post)
        .where(Post.posted.is_(True))
        .order_by(desc(Post.posted_at))
    )
    return list(db.scalars(stmt).all())


def due_posts(db: Session, now: datetime, batch_size: int = 25):
    stmt = (
        select(Post)
        .where(
            Post.posted.is_(False),
            Post.status.in_(
                [
                    PostStatus.scheduled.value,
                    PostStatus.failed.value,
                ]
            ),
            Post.scheduled_datetime <= now,
            ((Post.next_retry_at.is_(None)) | (Post.next_retry_at <= now)),
        )
        .order_by(Post.scheduled_datetime.asc(), Post.id.asc())
        .limit(batch_size)
        .options(selectinload(Post.attempts))
    )

    return list(db.scalars(stmt).all())


# =========================
# UPDATE
# =========================
def update_post(db: Session, post: Post):
    db.commit()
    db.refresh(post)
    return post


def mark_posted(db: Session, post: Post):
    post.posted = True
    post.status = PostStatus.posted.value
    post.posted_at = datetime.utcnow()
    db.commit()


def mark_failed(db: Session, post: Post, error: str):
    post.status = PostStatus.failed.value
    post.last_error = error
    post.retry_count += 1
    db.commit()


# =========================
# DELETE
# =========================
def delete_post(db: Session, post: Post):
    db.delete(post)
    db.commit()


# =========================
# ATTEMPTS
# =========================
def add_attempt(
    db: Session,
    post: Post,
    platform: str,
    success: bool,
    url: str | None,
    error: str | None,
):
    attempt = PostAttempt(
        post_id=post.id,
        platform=platform,
        success=success,
        url=url,
        error=error,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt