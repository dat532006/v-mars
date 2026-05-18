"""Query batch service."""

import csv
import json
from pathlib import Path

from backend.database.connection import get_connection


class QueryBatchService:
    @staticmethod
    def read_query_source(path: str, source_type: str) -> list[dict]:
        """Read query rows from CSV, JSON, or JSONL."""
        source_path = Path(path)
        if not source_path.exists():
            raise FileNotFoundError(f"Query source not found: {path}")

        normalized_type = source_type.lower()
        if normalized_type == "csv":
            with source_path.open(encoding="utf-8", newline="") as file:
                return list(csv.DictReader(file))
        if normalized_type == "jsonl":
            rows: list[dict] = []
            with source_path.open(encoding="utf-8") as file:
                for line in file:
                    line = line.strip()
                    if line:
                        rows.append(json.loads(line))
            return rows
        if normalized_type == "json":
            data = json.loads(source_path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
            if isinstance(data, dict):
                return data.get("queries", [])

        raise ValueError(f"Unsupported source_type: {source_type}")

    @staticmethod
    def extract_query_id(row: dict, index: int) -> str:
        return str(row.get("query_id") or row.get("id") or f"q{index + 1:03d}")

    @staticmethod
    def extract_query_text(row: dict) -> str:
        return str(
            row.get("query_text")
            or row.get("query")
            or row.get("query_vi")
            or row.get("query_en")
            or ""
        )

    @staticmethod
    def import_batch(request) -> tuple[list[dict], str | None]:
        """Import batch and return queries list or error."""
        supported_types = {"csv", "json", "jsonl"}
        if request.source_type.lower() not in supported_types:
            return (
                [],
                f"Unsupported source_type: {request.source_type}. Supported types: {', '.join(supported_types)}",
            )

        try:
            rows = QueryBatchService.read_query_source(request.source_path, request.source_type)
        except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
            return [], str(exc)

        queries = []
        conn = get_connection()
        try:
            conn.execute(
                "INSERT OR REPLACE INTO query_batches "
                "(batch_id, source_type, source_path, scope_id, total_queries, status) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    request.batch_id,
                    request.source_type,
                    request.source_path,
                    request.default_scope_id,
                    len(rows),
                    "imported",
                ),
            )
            conn.execute("DELETE FROM query_items WHERE batch_id = ?", (request.batch_id,))
            for index, row in enumerate(rows):
                query_id = QueryBatchService.extract_query_id(row, index)
                query_text = QueryBatchService.extract_query_text(row)
                query_type = str(row.get("query_type") or row.get("type") or "unknown")
                conn.execute(
                    "INSERT INTO query_items (query_id, batch_id, query_text, query_type, status) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (query_id, request.batch_id, query_text, query_type, "todo"),
                )
                queries.append(
                    {
                        "query_id": query_id,
                        "query_text": query_text,
                        "query_type": query_type,
                        "status": "todo",
                        "scope_id": request.default_scope_id,
                    }
                )
            conn.commit()
        finally:
            conn.close()

        return queries, None

    @staticmethod
    def get_batch(batch_id: str) -> tuple[dict | None, list[dict]]:
        """Get batch details and items."""
        conn = get_connection()
        try:
            batch = conn.execute(
                "SELECT batch_id, scope_id, total_queries FROM query_batches WHERE batch_id = ?",
                (batch_id,),
            ).fetchone()
            rows = conn.execute(
                "SELECT query_id, query_text, query_type, status, selected_answer, confidence, notes "
                "FROM query_items WHERE batch_id = ? ORDER BY query_id",
                (batch_id,),
            ).fetchall()
        finally:
            conn.close()

        if batch is None:
            return None, []

        queries = [dict(row) for row in rows]
        return dict(batch), queries
