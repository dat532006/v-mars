"""V-MARS API routes.

Bám theo docs/Architecture/api_contract.md.
Tất cả endpoints trả ApiResponse envelope chuẩn.
Search endpoints use engine from backend.search.provider.
"""

from __future__ import annotations

import time
import uuid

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
from backend.services.query_batch_service import QueryBatchService
from backend.services.scope_service import ScopeService
from backend.services.search_log_service import SearchLogService
from backend.services.submission_service import SubmissionService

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

    video_ids, warnings, scope_error = ScopeService.resolve_search_scope(request.filters)
    if scope_error:
        return ApiResponse(
            success=False,
            data=None,
            message=scope_error,
            meta=_make_meta(start, warnings=[scope_error]),
        )

    results = engine.search_by_text(request.query, request.top_k, video_ids=video_ids)

    # Persist search log (CR-02)
    elapsed = int((time.time() - start) * 1000)
    SearchLogService.log_search(
        query_raw=request.query,
        search_mode=request.mode,
        results=results,
        total_time_ms=elapsed,
        filters=request.filters.model_dump(),
    )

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
    submission_id = SubmissionService.submit_record(request)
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
    queries, error = QueryBatchService.import_batch(request)
    if error:
        return ApiResponse(success=False, data=None, message=error)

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
    batch_data, queries = QueryBatchService.get_batch(batch_id)
    if not batch_data:
        return ApiResponse(success=False, data=None, message=f"Batch {batch_id} not found")

    status_counts: dict[str, int] = {}
    for row in queries:
        status = str(row["status"])
        status_counts[status] = status_counts.get(status, 0) + 1

    return ApiResponse(
        data={
            "batch_id": batch_id,
            "scope_id": batch_data["scope_id"],
            "total": batch_data["total_queries"],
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
    updated = SubmissionService.update_selection(query_id, request)
    if not updated:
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
    data, error = SubmissionService.export_submission(request)
    if error:
        return ApiResponse(success=False, data=None, message=error)

    return ApiResponse(data=data, message="Submission exported")


@router.post("/submission/validate")
async def validate_submission(request: SubmissionValidateRequest) -> ApiResponse:
    """POST /api/submission/validate - Validate submission file."""
    result = SubmissionService.validate_submission(request, db_path=settings.db_path)
    return ApiResponse(
        success=bool(result.get("valid")),
        data=result,
        message="Validation passed" if result.get("valid") else "Validation failed",
    )
