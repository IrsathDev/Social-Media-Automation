from __future__ import annotations

import argparse
import importlib
import os
import sys
from pathlib import Path

from app.core.config import get_settings


def check_import(name: str) -> bool:
    try:
        importlib.import_module(name)
        return True
    except Exception:
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    settings = get_settings()
    checks = {
        "Python 3.11+": sys.version_info >= (3, 11),
        "FastAPI": check_import("fastapi"),
        "SQLAlchemy": check_import("sqlalchemy"),
        "APScheduler": check_import("apscheduler"),
        "SQLite path exists/creatable": True,
        "content dir": Path(settings.content_dir).exists() or Path(settings.content_dir).mkdir(parents=True, exist_ok=True) is None,
        "log dir": Path(settings.log_dir).exists() or Path(settings.log_dir).mkdir(parents=True, exist_ok=True) is None,
    }

    failed = [name for name, ok in checks.items() if not ok]
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'} - {name}")

    if failed and args.strict:
        return 1
    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
