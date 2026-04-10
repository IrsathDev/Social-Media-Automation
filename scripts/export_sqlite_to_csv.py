from __future__ import annotations

import argparse
import csv
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Post
from app.db.base import Base


def main() -> int:
    parser = argparse.ArgumentParser(description="Export posts from SQLite to CSV")
    parser.add_argument("--db", default="sqlite:///./data/social_posts.db")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    db_url = args.db if args.db.startswith("sqlite:") else f"sqlite:///{Path(args.db).resolve()}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)

    with SessionLocal() as db, out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "post_id", "title", "platforms", "post_type", "caption", "hashtags",
            "media_path", "scheduled_datetime", "posted", "status", "post_urls",
            "last_error", "retry_count", "created_at", "updated_at", "posted_at",
        ])
        for post in db.query(Post).order_by(Post.scheduled_datetime.asc()).all():
            writer.writerow([
                post.post_id,
                post.title or "",
                ",".join(post.platforms or []),
                post.post_type,
                post.caption,
                post.hashtags,
                post.media_path or "",
                post.scheduled_datetime.isoformat(sep=" "),
                str(post.posted),
                post.status,
                post.post_urls,
                post.last_error or "",
                post.retry_count,
                post.created_at.isoformat(sep=" ") if post.created_at else "",
                post.updated_at.isoformat(sep=" ") if post.updated_at else "",
                post.posted_at.isoformat(sep=" ") if post.posted_at else "",
            ])
    print(f"Exported to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
