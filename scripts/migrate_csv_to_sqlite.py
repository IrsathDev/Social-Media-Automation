from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.db.models import Post
from app.db.session import engine as default_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("csv_migration")


def _parse_bool(value: str) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def _parse_dt(value: str) -> datetime:
    value = value.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
        try:
            dt = datetime.strptime(value, fmt)
            return dt
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"Invalid datetime: {value}") from exc


def _hash_row(row: dict[str, str]) -> str:
    normalized = json.dumps({k: (v or "").strip() for k, v in sorted(row.items())}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate schedule.csv into SQLite")
    parser.add_argument("--csv", required=True, help="Path to schedule.csv")
    parser.add_argument("--db", required=True, help="SQLite DB path or SQLAlchemy database URL")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if args.db.startswith("sqlite:"):
        db_url = args.db
    else:
        db_url = f"sqlite:///{Path(args.db).resolve()}"

    local_engine = create_engine(db_url, connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=local_engine, autoflush=False, autocommit=False, expire_on_commit=False)

    Base.metadata.create_all(bind=local_engine)

    imported = 0
    skipped = 0
    invalid = 0

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh, SessionLocal() as db:
        reader = csv.DictReader(fh)
        required = {"post_id", "platforms", "post_type", "media_path", "caption", "hashtags", "scheduled_datetime", "posted", "post_urls"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"CSV missing required columns: {', '.join(sorted(missing))}")

        for idx, row in enumerate(reader, start=2):
            try:
                source_hash = _hash_row(row)
                exists = db.query(Post).filter(Post.source_hash == source_hash).first()
                if exists:
                    skipped += 1
                    continue

                post = Post(
                    post_id=(row.get("post_id") or f"legacy_{idx}").strip(),
                    source_hash=source_hash,
                    source_row_number=idx,
                    title=(row.get("title") or None),
                    platforms=[p.strip().lower() for p in (row.get("platforms") or "").split(",") if p.strip()],
                    post_type=(row.get("post_type") or "text").strip(),
                    caption=(row.get("caption") or "").strip(),
                    hashtags=(row.get("hashtags") or "").strip(),
                    media_path=(row.get("media_path") or None) or None,
                    scheduled_datetime=_parse_dt(row.get("scheduled_datetime") or ""),
                    posted=_parse_bool(row.get("posted") or "false"),
                    status="posted" if _parse_bool(row.get("posted") or "false") else "scheduled",
                    post_urls=json.loads(row.get("post_urls") or "{}") if row.get("post_urls") else {},
                    platform_results={},
                    published_platforms=[],
                    failed_platforms=[],
                    retry_count=0,
                    max_retries=3,
                    posted_at=datetime.now(timezone.utc).replace(tzinfo=None) if _parse_bool(row.get("posted") or "false") else None,
                )
                db.add(post)
                db.commit()
                imported += 1
            except Exception as exc:
                invalid += 1
                db.rollback()
                logger.error("Row %s invalid: %s | data=%s", idx, exc, row)

    logger.info("Migration finished. imported=%s skipped=%s invalid=%s", imported, skipped, invalid)
    return 0 if invalid == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
