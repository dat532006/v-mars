"""V-MARS API routes.

Bám theo docs/Architecture/api_contract.md.
Tất cả endpoints trả ApiResponse envelope chuẩn.
Search endpoints use engine from backend.search.provider.
"""

from __future__ import annotations

import csv
import json
import time
import uuid
from pathlib import Path as FilePath

from fastapi import APIRouter, Path

from backend.api.models import (
    ApiMeta,
    ApiResponse,
    QueryBatchImportRequest,
    QuerySelectionRequest,
    SearchRequest,
    SimilarSearchRequest,
    SubmissionExportRequest,
    SubmissionValidateRequest,
    SubmitRequest,
)
from backend.config import settings
from backend.database.connection import get_connection
from backend.search.provider import get_search_engine, get_search_fallback_reason

router = APIRouter()


def _make_meta(start: float, **kwargs) -> ApiMeta:
    """Build response metadata with timing."""
    elapsed = int((time.time() - start) * 1000)
    return ApiMeta(
        query_time_ms=elapsed,
        request_id=f"req_{uuid.uuid4().hex[:8]}",
        **kwargs,
    )


def _static_url(data_path: str | None, mount: str) -> str | None:
    """Convert a data-relative file path to a FastAPI static URL."""
    if not data_path:
        return None
    normalized = data_path.replace("\\", "/")
    prefix = f"data/{mount}/"
    if normalized.startswith(prefix):
        return f"/{mount}/{normalized.removeprefix(prefix)}"
    if normalized.startswith(f"/{mount}/"):
        return normalized
    return normalized


def _resolve_search_scope(filters) -> tuple[list[str] | None, list[str], str | None]:
    """Resolve scope_id/video_ids into a final video_id filter."""
    warnings: list[str] = []
    explicit_video_ids = filters.video_ids or []
    scope_id = filters.scope_id

    if not scope_id or scope_id == settings.default_scope_id:
        return (explicit_video_ids or None), warnings, None

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT video_ids_json FROM data_scopes WHERE scope_id = ?",
            (scope_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None, warnings, f"Unknown scope_id: {scope_id}"

    scope_video_ids = json.loads(row["video_ids_json"])
    if explicit_video_ids:
        scope_set = set(scope_video_ids)
        video_ids = [video_id for video_id in explicit_video_ids if video_id in scope_set]
        warnings.append("Applied intersection of scope_id and explicit video_ids")
    else:
        video_ids = scope_video_ids

    return video_ids, warnings, None


def _read_query_source(path: str, source_type: str) -> list[dict]:
    """Read query rows from CSV, JSON, or JSONL."""
    source_path = FilePath(path)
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


def _query_id(row: dict, index: int) -> str:
    """Extract query id from supported query schemas."""
    return str(row.get("query_id") or row.get("id") or f"q{index + 1:03d}")


def _query_text(row: dict) -> str:
    """Extract query text from supported query schemas."""
    return str(
        row.get("query_text")
        or row.get("query")
        or row.get("query_vi")
        or row.get("query_en")
        or ""
    )


@router.get("/health")
async def health_check() -> ApiResponse:
    """GET /api/health - System health and status."""
    engine = get_search_engine()
    is_mock = engine.engine_name == "mock"
    return ApiResponse(
        data={
            "status": "ok",
            "dataset_release": settings.dataset_release,
            "index_version": engine.engine_name,
            "vector_backend": "faiss",
            "text_backend": "sqlite",
            "search_mode": engine.engine_name,
            "models_loaded": [] if is_mock else [engine.engine_name],
            "fallback_reason": get_search_fallback_reason() if is_mock else None,
        },
        message="V-MARS is running",
    )


@router.post("/search")
async def search(request: SearchRequest) -> ApiResponse:
    """POST /api/search - Manual search."""
    start = time.time()
    engine = get_search_engine()
    video_ids, warnings, scope_error = _resolve_search_scope(request.filters)
    if scope_error:
        return ApiResponse(
            success=False,
            data=None,
            message=scope_error,
            meta=_make_meta(start, warnings=[scope_error]),
        )

    results = engine.search_by_text(request.query, request.top_k, video_ids=video_ids)

    return ApiResponse(
        data={
            "query_plan": {
                "query_en": request.query,
                "query_type": "visual",
                "ocr_keywords": [],
                "objects": [],
                "scope_id": request.filters.scope_id or settings.default_scope_id,
            },
            "results": results,
            "total": len(results),
        },
        message="Search completed",
        meta=_make_meta(start, models_used=[engine.engine_name], warnings=warnings),
    )


@router.post("/search/similar")
async def search_similar(request: SimilarSearchRequest) -> ApiResponse:
    """POST /api/search/similar - Search by frame anchor."""
    start = time.time()
    engine = get_search_engine()
    results = engine.search_by_frame(request.frame_id, request.top_k)
    return ApiResponse(
        data={
            "anchor_frame_id": request.frame_id,
            "results": results,
        },
        meta=_make_meta(start, models_used=[engine.engine_name]),
    )


@router.get("/frame/{frame_id}")
async def get_frame(frame_id: str = Path(..., description="Frame ID")) -> ApiResponse:
    """GET /api/frame/{frame_id} - Frame metadata detail."""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT frame_id, video_id, timestamp, frame_path, thumbnail_path "
            "FROM frames WHERE frame_id = ?",
            (frame_id,),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return ApiResponse(success=False, message=f"Frame {frame_id} not found")

    return ApiResponse(
        data={
            "frame_id": row["frame_id"],
            "video_id": row["video_id"],
            "timestamp": row["timestamp"],
            "frame_url": _static_url(row["frame_path"], "frames"),
            "thumbnail_url": _static_url(row["thumbnail_path"], "thumbnails"),
            "ocr": [],
            "asr": [],
            "objects": [],
            "caption": None,
        }
    )


@router.post("/submit")
async def submit(request: SubmitRequest) -> ApiResponse:
    """POST /api/submit - Record submission."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO submission_log "
            "(query_id, query_text, submitted_frame, submitted_video, submitted_time, method, confidence) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                request.query_id,
                request.query_text,
                request.frame_id,
                request.video_id,
                request.timestamp,
                request.method,
                request.confidence,
            ),
        )
        conn.commit()
        submission_id = cursor.lastrowid
    finally:
        conn.close()

    return ApiResponse(
        data={
            "submission_id": submission_id,
            "export_status": "pending",
            "submitted_frame": request.frame_id,
        },
        message="Submission recorded",
    )


@router.post("/query-batch/import")
async def import_query_batch(request: QueryBatchImportRequest) -> ApiResponse:
    """POST /api/query-batch/import - Import query list."""
    try:
        rows = _read_query_source(request.source_path, request.source_type)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        return ApiResponse(success=False, data=None, message=str(exc))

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
            query_id = _query_id(row, index)
            query_text = _query_text(row)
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

    return ApiResponse(
        data={
            "batch_id": request.batch_id,
            "total_queries": len(queries),
            "queries": queries,
            "warnings": [],
        },
        message="Query batch imported",
    )


@router.get("/query-batch/{batch_id}")
async def get_query_batch(
    batch_id: str = Path(..., description="Batch ID"),
) -> ApiResponse:
    """GET /api/query-batch/{batch_id} - Batch status."""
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
        return ApiResponse(success=False, data=None, message=f"Batch {batch_id} not found")

    queries = [dict(row) for row in rows]
    status_counts: dict[str, int] = {}
    for row in queries:
        status = str(row["status"])
        status_counts[status] = status_counts.get(status, 0) + 1

    return ApiResponse(
        data={
            "batch_id": batch_id,
            "scope_id": batch["scope_id"],
            "total": batch["total_queries"],
            "status_counts": status_counts,
            "queries": queries,
        }
    )


@router.patch("/query/{query_id}/selection")
async def update_query_selection(
    request: QuerySelectionRequest,
    query_id: str = Path(..., description="Query ID"),
) -> ApiResponse:
    """PATCH /api/query/{query_id}/selection - Save selected answer."""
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
    finally:
        conn.close()

    if cursor.rowcount == 0:
        return ApiResponse(success=False, data=None, message=f"Query {query_id} not found")

    return ApiResponse(
        data={
            "query_id": query_id,
            "status": "selected",
            "selected_answer": request.selected_answer.model_dump(),
        },
        message="Selection saved",
    )


@router.post("/submission/export")
async def export_submission(request: SubmissionExportRequest) -> ApiResponse:
    """POST /api/submission/export - Export submission file."""
    output_path = FilePath(request.output_path or "submissions/mock.csv")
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
        return ApiResponse(
            success=False, data=None, message=f"No query items for batch {request.batch_id}"
        )

    with output_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["query_id", "video_id", "frame_id", "timestamp", "confidence", "method"],
        )
        writer.writeheader()
        for row in rows:
            selected = json.loads(row["selected_answer"]) if row["selected_answer"] else {}
            writer.writerow(
                {
                    "query_id": row["query_id"],
                    "video_id": selected.get("video_id", ""),
                    "frame_id": selected.get("frame_id") or selected.get("evidence_frame_id", ""),
                    "timestamp": selected.get("timestamp", ""),
                    "confidence": row["confidence"] if request.include_confidence else "",
                    "method": "manual",
                }
            )

    return ApiResponse(
        data={
            "submission_id": output_path.stem,
            "file": str(output_path),
            "adapter": request.adapter,
            "query_count": len(rows),
            "status": "exported",
        },
        message="Submission exported",
    )


@router.post("/submission/validate")
async def validate_submission(request: SubmissionValidateRequest) -> ApiResponse:
    """POST /api/submission/validate - Validate submission file."""
    from scripts.validate_submission import validate_csv

    result = validate_csv(request.file, db_path=settings.db_path)
    return ApiResponse(
        success=bool(result.get("valid")),
        data=result,
        message="Validation passed" if result.get("valid") else "Validation failed",
    )
