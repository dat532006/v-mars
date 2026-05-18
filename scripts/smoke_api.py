"""Smoke test the W1 FastAPI health and search endpoints.

This script intentionally avoids pytest so it can run in a fresh W1 dev
environment with only the project requirements installed.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Ensure settings picks up the smoke database before backend modules import it.
DEFAULT_DB_PATH = "data/vmars_smoke.db"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def _remove_sqlite_files(db_path: Path) -> None:
    """Remove the smoke DB and SQLite sidecar files if they already exist."""
    for suffix in ("", "-wal", "-shm"):
        path = Path(f"{db_path}{suffix}")
        if path.exists():
            path.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run W1 API smoke checks")
    parser.add_argument(
        "--db-path",
        default=DEFAULT_DB_PATH,
        help="SQLite database path used for isolated smoke data",
    )
    args = parser.parse_args()

    db_path = Path(args.db_path)
    os.environ["DB_PATH"] = str(db_path)

    # Imports must happen after DB_PATH is set.
    from fastapi.testclient import TestClient

    from backend.app import app
    from backend.database.connection import init_database
    from backend.search.provider import get_search_fallback_reason
    from scripts.init_db import insert_demo_data

    _remove_sqlite_files(db_path)
    conn = init_database(str(db_path))
    try:
        insert_demo_data(conn)
    finally:
        conn.close()

    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200, health.text
        health_body = health.json()
        assert health_body["success"] is True, health_body
        assert health_body["data"]["status"] == "ok", health_body
        assert "search_mode" in health_body["data"], health_body

        search = client.post(
            "/api/search",
            json={
                "query": "người đi xe máy",
                "top_k": 3,
                "filters": {"scope_id": "all"},
            },
        )
        assert search.status_code == 200, search.text
        search_body = search.json()
        assert search_body["success"] is True, search_body
        assert search_body["data"]["total"] == 3, search_body
        assert len(search_body["data"]["results"]) == 3, search_body

        scoped = client.post(
            "/api/search",
            json={
                "query": "test scope",
                "top_k": 3,
                "filters": {"scope_id": "missing_scope"},
            },
        )
        assert scoped.status_code == 200, scoped.text
        scoped_body = scoped.json()
        assert scoped_body["success"] is False, scoped_body
        assert "Unknown scope_id" in scoped_body["message"], scoped_body

    fallback_reason = get_search_fallback_reason()
    print("smoke_api: PASS")
    print(f"db_path={db_path}")
    print(f"search_fallback_reason={fallback_reason or 'none'}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"smoke_api: FAIL - {exc}", file=sys.stderr)
        raise
