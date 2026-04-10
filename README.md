# Social Media Automation Upgrade

This project upgrades a CSV-based social posting workflow into a Dockerized FastAPI application backed by SQLite.

## What is included

- FastAPI admin UI and JSON API
- SQLite database with SQLAlchemy 2.x
- APScheduler-based due-post processor
- Migration script from `schedule.csv`
- CSV export script for backups
- Dockerfile and Docker Compose
- Platform handlers for LinkedIn, Facebook, Instagram, and X/Twitter via Make.com webhook
- Cloudinary image hosting for Instagram compatibility
- UTF-8 safe logging on Windows and Linux

## Folder structure

```text
app/
  core/
  db/
  handlers/
  services/
  templates/
scripts/
content/
data/
logs/
```

## Run locally

1. Create a virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in secrets.
4. Start the app:
   ```bash
   uvicorn app.main:app --reload
   ```

## Run with Docker

1. Copy `.env.example` to `.env`
2. Build and start:
   ```bash
   docker compose up --build
   ```
3. Open:
   ```text
   http://localhost:8000
   ```

## Migration from CSV

Run:

```bash
python scripts/migrate_csv_to_sqlite.py --csv content/schedule.csv --db data/social_posts.db
```

## Export database to CSV

Run:

```bash
python scripts/export_sqlite_to_csv.py --db data/social_posts.db --output backups/posts_export.csv
```

## Notes

- SQLite is excellent for a single-server deployment and light-to-medium scheduling workloads.
- For multiple app replicas, move to PostgreSQL and use a distributed locking strategy for the scheduler.
- The scheduler is intentionally a single-process background job runner to avoid duplicate posting jobs on restart.
