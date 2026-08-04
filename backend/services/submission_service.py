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

from backend.aic.atomic_io import atomic_write_text
from backend.config import settings
from backend.database.connection import get_connection


def _resolve_under(root: str | Path, user_path: str | Path) -> Path | None:
    """Resolve ``user_path`` and confirm it stays inside ``root``; else None.

    Same containment idiom the video-preview resolver uses
    (``backend/api/routes.py::_resolve_video_preview``): resolve both sides and
    let ``Path.relative_to`` raise ``ValueError`` when the candidate escapes the
    root. Blocks ``..`` traversal and absolute paths that point elsewhere. The
    file need not exist yet (export writes it), so only the parent chain is
    normalized — no ``strict=True``.
    """
    root_resolved = Path(root).resolve()
    candidate = (root_resolved / Path(user_path)).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError:
        return None
    return candidate


def _logical_path(path: str | Path) -> str:
    """Return an API-safe path relative to the current submission root."""
    root = Path(settings.submission_dir).resolve()
    candidate = Path(path).resolve()
    try:
        return candidate.relative_to(root).as_posix()
    except ValueError:
        return Path(path).name


def _redact_paths(result: dict, real_path: str | Path) -> dict:
    """Replace filesystem spellings in validator messages at the API boundary."""
    path = Path(real_path)
    display_path = _logical_path(path)
    spellings = {str(path), path.as_posix()}

    def redact(message: str) -> str:
        for spelling in spellings:
            message = message.replace(spelling, display_path)
        return message

    for error in result.get("errors", []):
        if isinstance(error, dict) and isinstance(error.get("message"), str):
            error["message"] = redact(error["message"])
    for index, warning in enumerate(result.get("warnings", [])):
        if isinstance(warning, str):
            result["warnings"][index] = redact(warning)
        elif isinstance(warning, dict) and isinstance(warning.get("message"), str):
            warning["message"] = redact(warning["message"])
    return result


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

        # Resolve the output path under the configured submission root BEFORE
        # touching the filesystem — a caller-supplied ``../`` or absolute path
        # must never let export write (or mkdir) outside submissions/.
        requested = request.output_path or "mock.csv"
        output_path = _resolve_under(settings.submission_dir, requested)
        if output_path is None:
            return None, f"Invalid output_path: {request.output_path!r} escapes the submission dir"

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

        # Atomic write: the path was validated above, so the helper's
        # parent-mkdir side effect stays inside the submission root. A raise
        # mid-write leaves any previous submission untouched (PR56-NEW-005).
        with atomic_write_text(output_path) as file:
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
            "file": _logical_path(output_path),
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

        safe_file = _resolve_under(settings.submission_dir, request.file)
        if safe_file is None:
            return {
                "valid": False,
                "errors": [
                    {
                        "row": 0,
                        "field": "file",
                        "message": f"Invalid file path: {request.file!r} escapes the submission dir",
                    }
                ],
                "warnings": [],
            }

        from scripts.validate_submission import validate_csv

        return _redact_paths(validate_csv(str(safe_file), db_path=db_path), safe_file)
