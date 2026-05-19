"""Search log service."""

import json
import logging
from typing import Any

from backend.database.connection import get_connection

logger = logging.getLogger("vmars.search_log")


class SearchLogService:
    @staticmethod
    def log_search(
        query_raw: str,
        search_mode: str,
        results: list[dict],
        total_time_ms: int,
        session_id: str | None = None,
        filters: dict[str, Any] | None = None,
    ) -> None:
        """Persist search log to database without blocking the search response."""
        try:
            conn = get_connection()
            try:
                top10 = [r["video_id"] + ":" + r["frame_id"] for r in results[:10]]
                conn.execute(
                    "INSERT INTO search_logs "
                    "(session_id, query_raw, query_parsed, search_mode, results_top10, "
                    "total_time_ms, notes) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        session_id,
                        query_raw,
                        json.dumps(filters) if filters else None,
                        search_mode,
                        json.dumps(top10),
                        total_time_ms,
                        "Automated log",
                    ),
                )
                conn.commit()
            finally:
                conn.close()
        except Exception:
            logger.warning("Failed to persist search log; search response continues", exc_info=True)
