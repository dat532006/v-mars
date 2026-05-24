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
        retrieval_channels: list[str] | None = None,
        fusion_weights: dict[str, float] | None = None,
        warnings: list[str] | None = None,
    ) -> None:
        """Persist search log to database without blocking the search response."""
        try:
            conn = get_connection()
            try:
                available_columns = {
                    row["name"] for row in conn.execute("PRAGMA table_info(search_logs)")
                }
                top10 = [
                    f"{r.get('video_id', '')}:{r.get('frame_id', '')}"
                    for r in results[:10]
                ]
                notes = {
                    "source": "automated",
                    "warnings": warnings or [],
                }
                columns = [
                    "session_id",
                    "query_raw",
                    "query_parsed",
                    "search_mode",
                    "results_top10",
                    "total_time_ms",
                    "notes",
                ]
                values: list[Any] = [
                    session_id,
                    query_raw,
                    json.dumps(filters, ensure_ascii=False) if filters else None,
                    search_mode,
                    json.dumps(top10, ensure_ascii=False),
                    total_time_ms,
                    json.dumps(notes, ensure_ascii=False),
                ]
                if "retrieval_channels" in available_columns:
                    columns.append("retrieval_channels")
                    values.append(json.dumps(retrieval_channels or [], ensure_ascii=False))
                if "fusion_weights" in available_columns:
                    columns.append("fusion_weights")
                    values.append(json.dumps(fusion_weights or {}, ensure_ascii=False))

                placeholders = ", ".join("?" for _ in columns)
                conn.execute(
                    f"INSERT INTO search_logs ({', '.join(columns)}) "
                    f"VALUES ({placeholders})",
                    values,
                )
                conn.commit()
            finally:
                conn.close()
        except Exception:
            logger.warning("Failed to persist search log; search response continues", exc_info=True)
