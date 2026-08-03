"""Submission service.

Scope note (2026-08-03): this service backs the **interactive-round** demo
workflow, where a human picks one best answer per query
(``query_items.selected_answer`` is a singular JSON column — see
``backend/database/schema.sql``) and submits it. It is intentionally
single-answer; that is correct for that workflow, not a bug.

The AIC 2026 **preliminary round** is a Codabench-style batch submission that
allows up to 100 ranked answers per query and has no wrong-answer penalty
(BTC rules 2.2), which rewards filling every slot. That is a different data
shape (no single "selected" answer — a ranked candidate list) and is handled
by ``backend/aic/submission.py`` (`export_answers_aic_ranked_csv`), fed by
``scripts/aic_search.py``. Retrofitting top-100 export onto this service's
single-``selected_answer`` model would require either a real schema change
(a ranked-candidates table) or padding 100 rows with one duplicated answer —
the latter is strictly worse than submitting once, since it burns slots for
zero additional coverage. Do not do that; extend the AIC-side module instead.
"""

import csv
import json
from pathlib import Path

from backend.database.connection import get_connection


class SubmissionService:
    @staticmethod
    def submit_record(request) -> int:
        """Record submission and return submission ID."""
        conn = get_connection()
        try:
            cursor = conn.execute(
                "INSERT INTO submission_log "
                "(batch_id, query_id, query_type, query_text, dataset_scope, submitted_frame, "
                "submitted_video, submitted_time, answer_text, method, confidence, adapter, "
                "config_version, index_version) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    request.batch_id,
                    request.query_id,
                    request.query_type,
                    request.query_text,
                    request.dataset_scope,
                    request.frame_id,
                    request.video_id,
                    request.timestamp,
                    request.answer_text,
                    request.method,
                    request.confidence,
                    request.adapter,
                    request.config_version,
                    request.index_version,
                ),
            )
            conn.commit()
            submission_id = cursor.lastrowid
        finally:
            conn.close()
        return submission_id

    @staticmethod
    def update_selection(query_id: str, request) -> bool:
        """Update query selection status. Return True if updated."""
        selected_answer_json = json.dumps(request.selected_answer.model_dump(), ensure_ascii=False)
        conn = get_connection()
        try:
            cursor = conn.execute(
                "UPDATE query_items "
                "SET selected_answer = ?, confidence = ?, notes = ?, status = 'selected', "
                "updated_at = datetime('now') "
                "WHERE query_id = ? AND batch_id = ?",
                (
                    selected_answer_json,
                    request.confidence,
                    request.notes,
                    query_id,
                    request.batch_id,
                ),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    @staticmethod
    def export_submission(request) -> tuple[dict | None, str | None]:
        """Export submission to file."""
        if request.adapter != "generic_csv":
            return None, f"Unsupported adapter: {request.adapter}. Only 'generic_csv' is supported."

        output_path = Path(request.output_path or "submissions/mock.csv")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT query_id, query_text, selected_answer, confidence "
                "FROM query_items WHERE batch_id = ? ORDER BY query_id",
                (request.batch_id,),
            ).fetchall()
        finally:
            conn.close()

        if not rows:
            return None, f"No query items for batch {request.batch_id}"

        with output_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "query_id",
                    "video_id",
                    "frame_id",
                    "timestamp",
                    "confidence",
                    "method",
                ],
            )
            writer.writeheader()
            for row in rows:
                selected = json.loads(row["selected_answer"]) if row["selected_answer"] else {}
                writer.writerow(
                    {
                        "query_id": row["query_id"],
                        "video_id": selected.get("video_id", ""),
                        "frame_id": selected.get("frame_id")
                        or selected.get("evidence_frame_id", ""),
                        "timestamp": selected.get("timestamp", ""),
                        "confidence": row["confidence"] if request.include_confidence else "",
                        "method": "manual",
                    }
                )

        return {
            "submission_id": output_path.stem,
            "file": str(output_path),
            "adapter": request.adapter,
            "query_count": len(rows),
            "status": "exported",
        }, None

    @staticmethod
    def validate_submission(request, db_path: str) -> dict:
        """Validate submission file."""
        if request.adapter != "generic_csv":
            return {
                "valid": False,
                "errors": [
                    {
                        "row": 0,
                        "field": "adapter",
                        "message": f"Unsupported adapter: {request.adapter}",
                    }
                ],
                "warnings": [],
            }

        from scripts.validate_submission import validate_csv

        return validate_csv(request.file, db_path=db_path)
