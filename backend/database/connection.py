"""SQLite connection helper and schema initialization."""

from __future__ import annotations

import logging
import os
import sqlite3
from pathlib import Path

from backend.config import settings

_SCHEMA_PATH = Path(__file__).parent / "schema.sql"

logger = logging.getLogger("vmars.database")


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Get a SQLite connection with WAL mode and foreign keys enabled.

    Journal mode selection (in order):
    1. Preferred mode from env var ``SQLITE_JOURNAL_MODE`` (default ``WAL``).
    2. If preferred mode fails, fall back to ``TRUNCATE`` with a warning log.
    3. If ``TRUNCATE`` also fails, let ``sqlite3.OperationalError`` propagate —
       the MEMORY journal is intentionally excluded because it risks DB
       corruption on crash.
    """
    path = db_path or settings.db_path
    Path(path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    preferred_mode = os.getenv("SQLITE_JOURNAL_MODE", "WAL").upper()
    allowed_modes = {"DELETE", "TRUNCATE", "PERSIST", "WAL", "OFF"}
    if preferred_mode not in allowed_modes:
        preferred_mode = "WAL"
    try:
        conn.execute(f"PRAGMA journal_mode={preferred_mode}")
    except sqlite3.OperationalError as exc:
        logger.warning(
            "journal_mode=%s failed (%s); falling back to TRUNCATE",
            preferred_mode,
            exc,
        )
        conn.execute("PRAGMA journal_mode=TRUNCATE")  # propagate if this also fails
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_database(db_path: str | None = None) -> sqlite3.Connection:
    """Create all tables from schema.sql if they don't exist.

    Returns the connection for further use.
    """
    conn = get_connection(db_path)
    schema_sql = _SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    conn.commit()
    return conn


def table_count(conn: sqlite3.Connection, table: str) -> int:
    """Return row count for a table."""
    cursor = conn.execute(f"SELECT COUNT(*) FROM {table}")  # noqa: S608
    return cursor.fetchone()[0]
