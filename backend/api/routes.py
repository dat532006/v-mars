"""V-MARS API routes.

Bám theo docs/Architecture/api_contract.md.
Tất cả endpoints trả ApiResponse envelope chuẩn.
Search endpoints use engine from backend.search.provider.
W2: hybrid dispatch + OCR detail.
"""

from __future__ import annotations

import importlib
import importlib.util
import inspect
import logging
import time
import uuid
from pathlib import Path as PathLib
from typing import Any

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
from backend.search.engine import BaseSearchEngine
from backend.search.provider import get_search_engine, get_search_fallback_reason
from backend.services.query_batch_service import QueryBatchService
from backend.services.scope_service import ScopeService
from backend.services.search_log_service import SearchLogService
from backend.services.submission_service import SubmissionService

logger = logging.getLogger("vmars.api")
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


def _append_warning(warnings: list[str], warning: str) -> None:
    """Append a warning once while preserving order."""
    if warning not in warnings:
        warnings.append(warning)


def _autoparse_search_payload(
    request: SearchRequest,
    warnings: list[str],
) -> dict[str, Any] | None:
    """Run LLM query_parser when the caller sent no English query (W4 LD-P1-1).

    Import-guarded like hybrid dispatch: parser failure falls back to the raw
    query plus `translation_not_available` — never a 500. Parser-level warnings
    (e.g. `translation_degraded`) pass through to `meta.warnings`.
    """
    if request.query_en or request.query_variants_en:
        return None
    try:
        from backend.search.query_parser import build_search_payload

        payload = build_search_payload(
            request.query_vi or request.query,
            scope_id=request.filters.scope_id or settings.default_scope_id,
        )
    except Exception:
        logger.exception("query_parser autoparse failed; using raw query")
        _append_warning(warnings, "translation_not_available")
        return None

    plan = payload.get("query_plan") or {}
    for parse_warning in plan.get("parse_warnings") or []:
        _append_warning(warnings, parse_warning)
    if not payload.get("query_en"):
        _append_warning(warnings, "translation_not_available")
        return None
    return payload


def _get_translated_query(
    request: SearchRequest,
    parsed: dict[str, Any] | None = None,
) -> str | None:
    """Return the preferred English query: caller payload first, then parser."""
    if request.query_en:
        return request.query_en
    if request.query_variants_en:
        return request.query_variants_en[0]
    if parsed:
        if parsed.get("query_en"):
            return parsed["query_en"]
        variants = parsed.get("query_variants_en") or []
        if variants:
            return variants[0]
    return None


def _get_vector_query(request: SearchRequest, parsed: dict[str, Any] | None = None) -> str:
    """Use LLM English output for vector search, otherwise fall back to raw query."""
    return _get_translated_query(request, parsed) or request.query


def _get_ocr_keywords(request: SearchRequest, parsed: dict[str, Any] | None = None) -> list[str]:
    """OCR keywords: caller payload first, then parser output."""
    if request.ocr_keywords:
        return request.ocr_keywords
    if parsed:
        return parsed.get("ocr_keywords") or []
    return []


def _get_asr_keywords(request: SearchRequest, parsed: dict[str, Any] | None = None) -> list[str]:
    """ASR keywords: caller payload first, then parser output."""
    if request.asr_keywords:
        return request.asr_keywords
    if parsed:
        return parsed.get("asr_keywords") or []
    return []


def _get_parsed_query_type(
    request: SearchRequest,
    parsed: dict[str, Any] | None = None,
) -> str | None:
    """Return the LLM/parser query type used by Retrieval fusion."""
    if request.query_type:
        return request.query_type
    if parsed:
        return (parsed.get("query_plan") or {}).get("query_type")
    return None


def _get_object_criteria(
    request: SearchRequest,
    parsed: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Object filter criteria: caller `filters.objects` wins, then parser labels.

    Wired after LLM-P1-1 (PR #41): parser labels are now guaranteed to be a
    subset of detector-emitted labels (guard test in query_parser lexicon), so
    they are safe for object_filter AND-intersection. Parser `object_counts`
    map to `min_count` when the query asks for more than one instance.
    """
    if request.filters.objects:
        return request.filters.objects
    if not parsed:
        return []
    labels = parsed.get("objects") or []
    counts = (parsed.get("query_plan") or {}).get("object_counts") or {}
    criteria: list[dict[str, Any]] = []
    for label in labels:
        criterion: dict[str, Any] = {"label": label}
        count = counts.get(label)
        if isinstance(count, int) and count > 1:
            criterion["min_count"] = count
        criteria.append(criterion)
    return criteria


def _build_query_plan(
    request: SearchRequest,
    parsed: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build transparent query routing metadata (W2 keys + additive W4 parser fields).

    `query_type` keeps its W2/W3 routing meaning (hybrid = multichannel dispatch
    requested); the parser classification ships additively as `parsed_query_type`.
    `objects` lists the effective filter labels (caller criteria or parser
    output) — wired into object_filter since LLM-P1-1 aligned the lexicon with
    detector labels.
    """
    translated_query = _get_translated_query(request, parsed)
    use_multichannel = (
        request.filters.use_siglip
        or request.filters.use_ocr
        or request.filters.use_asr
        or request.filters.use_objects
    )
    object_criteria = _get_object_criteria(request, parsed)
    plan: dict[str, Any] = {
        "query_vi": request.query_vi or request.query,
        "query_en": translated_query,
        "query_variants_en": request.query_variants_en
        or (parsed.get("query_variants_en") if parsed else None)
        or [],
        "vector_query": translated_query or request.query,
        "query_type": "hybrid" if use_multichannel else "visual",
        "parsed_query_type": _get_parsed_query_type(request, parsed),
        "ocr_keywords": _get_ocr_keywords(request, parsed),
        "asr_keywords": _get_asr_keywords(request, parsed),
        "objects": [
            criterion.get("label")
            for criterion in object_criteria
            if isinstance(criterion, dict) and criterion.get("label")
        ],
        "scope_id": request.filters.scope_id or settings.default_scope_id,
    }
    if parsed:
        parser_plan = parsed.get("query_plan") or {}
        plan["parse_method"] = parser_plan.get("parse_method")
        plan["search_strategy"] = parser_plan.get("search_strategy")
        plan["temporal_hint"] = parser_plan.get("temporal_hint")
    return plan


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
    """POST /api/search - Manual search.

    W2: dispatches to hybrid engine when use_ocr=true and hybrid is available,
    otherwise falls back to vector-only search with a warning.
    """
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

    models_used = [engine.engine_name]
    search_warnings = list(warnings)
    # W4 LD-P1-1: auto-parse/translate before any channel runs so raw Vietnamese
    # never reaches OpenCLIP silently. Warning semantics apply on EVERY path now
    # (W3 only warned when use_ocr was set).
    parsed = _autoparse_search_payload(request, search_warnings)
    query_plan = _build_query_plan(request, parsed)
    if not _get_translated_query(request, parsed):
        _append_warning(search_warnings, "translation_not_available")

    # W3: hybrid handles every text/metadata channel (OCR, ASR, object).
    # Trigger when any of them is enabled; Retrieval reads the flags from filters.
    use_multichannel = (
        request.filters.use_siglip
        or request.filters.use_ocr
        or request.filters.use_asr
        or request.filters.use_objects
    )
    if use_multichannel:
        results = _dispatch_hybrid(
            request,
            engine,
            video_ids,
            models_used,
            search_warnings,
            parsed,
        )
        _ensure_channel_warnings(
            request, results, search_warnings, _get_object_criteria(request, parsed)
        )
    else:
        results = engine.search_by_text(
            _get_vector_query(request, parsed),
            request.top_k,
            video_ids=video_ids,
        )

    # W4 Bước 7: optional VLM rerank after fusion. Gated by filters.use_rerank
    # (request) AND ENABLE_VLM_RERANK (env, checked inside the module). No-op /
    # warning when VLM unavailable; never fails the search.
    if request.filters.use_rerank:
        results = _dispatch_rerank(request, results, query_plan, search_warnings, models_used)

    # Persist search log (CR-02)
    elapsed = int((time.time() - start) * 1000)
    SearchLogService.log_search(
        query_raw=request.query,
        search_mode=request.mode,
        results=results,
        total_time_ms=elapsed,
        filters={
            "filters": request.filters.model_dump(),
            "query_plan": query_plan,
        },
        retrieval_channels=models_used,
        warnings=search_warnings,
    )

    return ApiResponse(
        data={
            "query_plan": query_plan,
            "results": results,
            "total": len(results),
        },
        message="Search completed",
        meta=_make_meta(start, models_used=models_used, warnings=search_warnings),
    )


def _dispatch_rerank(
    request: SearchRequest,
    results: list[dict],
    query_plan: dict[str, Any],
    search_warnings: list[str],
    models_used: list[str],
) -> list[dict]:
    """Leader-owned import-guard hook: VLM rerank after fusion (W4 Bước 7).

    Two independent gates: ``filters.use_rerank`` (request, checked at call site)
    AND ``ENABLE_VLM_RERANK`` (env, checked inside ``rerank_model.vlm_available``).
    LLM owns ``backend.search.rerank``; this only wires it into the request flow.
    VLM errors never fail the search — fall back to the fused results with a
    ``rerank_failed`` warning. Module-level warnings (vlm_unavailable,
    clip_mode_downgraded, …) are merged onto the response so UI/debug see them.
    """
    module_name = "backend.search.rerank"
    if importlib.util.find_spec(module_name) is None:
        _append_warning(search_warnings, "vlm_unavailable")
        return results

    try:
        rerank_results = importlib.import_module(module_name).rerank_results
        out = rerank_results(
            results,
            query_text=query_plan.get("query_vi") or request.query,
            rerank_mode=request.filters.rerank_mode,
            top_k=min(request.top_k, 30),
            enabled=request.filters.use_rerank,
        )
    except Exception:
        logger.exception("rerank failed, keeping fused results")
        _append_warning(search_warnings, "rerank_failed")
        return results

    meta = out.get("meta") or {}
    for warning in meta.get("warnings", []):
        _append_warning(search_warnings, warning)
    model = meta.get("model_used")
    if model and model != "none" and not meta.get("rerank_skipped"):
        models_used.append(f"rerank:{model}")
    return out.get("results", results)


def _dispatch_hybrid(
    request: SearchRequest,
    engine: BaseSearchEngine,
    video_ids: list[str] | None,
    models_used: list[str],
    search_warnings: list[str],
    parsed: dict[str, Any] | None = None,
) -> list[dict]:
    """Dispatch to hybrid search if available, else vector-only fallback.

    Retrieval W2 owns backend/search/hybrid_search.py.
    Leader only provides this import-guard dispatch hook. W4: parser output
    (query_en/ocr_keywords/search_strategy) rides along; `_call_hybrid_search`
    drops kwargs the Retrieval signature does not support yet, so
    `search_strategy` activates the moment Retrieval consumes it (RT-P1-1).
    """
    module_name = "backend.search.hybrid_search"
    if importlib.util.find_spec(module_name) is None:
        logger.info("hybrid_search not available, falling back to vector-only")
        _append_warning(search_warnings, "ocr_engine_not_available")
        return engine.search_by_text(
            _get_vector_query(request, parsed),
            request.top_k,
            video_ids=video_ids,
        )

    try:
        module = importlib.import_module(module_name)
        hybrid_search = module.hybrid_search
    except Exception:
        logger.exception("hybrid_search import failed, falling back to vector-only")
        _append_warning(search_warnings, "ocr_engine_failed")
        return engine.search_by_text(
            _get_vector_query(request, parsed),
            request.top_k,
            video_ids=video_ids,
        )

    parser_plan = (parsed or {}).get("query_plan") or {}
    try:
        results = _call_hybrid_search(
            hybrid_search,
            {
                "query": request.query,
                "query_vi": request.query_vi or request.query,
                "query_en": _get_translated_query(request, parsed),
                "query_variants_en": request.query_variants_en
                or ((parsed or {}).get("query_variants_en") or None),
                "vector_query": _get_vector_query(request, parsed),
                "ocr_keywords": _get_ocr_keywords(request, parsed) or None,
                "asr_keywords": _get_asr_keywords(request, parsed) or None,
                "objects": _get_object_criteria(request, parsed) or None,
                "query_type": _get_parsed_query_type(request, parsed),
                "search_strategy": parser_plan.get("search_strategy"),
                "top_k": request.top_k,
                "video_ids": video_ids,
                "filters": request.filters.model_dump(),
                "vector_engine": engine,
                "warnings": search_warnings,
            },
        )
        _report_channels(request, results, models_used, search_warnings)
        return results
    except Exception:
        logger.exception("hybrid_search failed, falling back to vector-only")
        _append_warning(search_warnings, "ocr_engine_failed")
        return engine.search_by_text(
            _get_vector_query(request, parsed),
            request.top_k,
            video_ids=video_ids,
        )


def _ensure_channel_warnings(
    request: SearchRequest,
    results: list[dict],
    search_warnings: list[str],
    object_criteria: list[dict] | None = None,
) -> None:
    """Emit `<channel>_data_not_available` for ASR/object filters that ran silently.

    W2 hybrid short-circuits to vector-only when use_ocr is false and never signals
    that ASR/object produced nothing, so a request with use_asr/use_objects could
    return vector results with empty warnings. We add the data-missing warning when
    such a channel is enabled but contributed no score and emitted no warning. OCR is
    excluded: its data/engine warnings are owned by hybrid_search (W2 semantics).

    W4 (RT-P2-1): the object channel only counts as "enabled" when the request
    actually carries object criteria (`filters.objects`/`filters.colors`) or the
    parser produced wired criteria (`object_criteria`, post LLM-P1-1). A query
    without any criteria legitimately gets no object contribution — warning there
    made the benchmark honesty gate flag every plain-text query as fallback.
    """
    if "ocr_engine_not_available" in search_warnings or "ocr_engine_failed" in search_warnings:
        return

    has_object_criteria = bool(object_criteria or request.filters.objects or request.filters.colors)
    for enabled, channel_key, warning in (
        (request.filters.use_asr, "asr", "asr_data_not_available"),
        (
            request.filters.use_objects and has_object_criteria,
            "object",
            "object_data_not_available",
        ),
    ):
        if not enabled or warning in search_warnings:
            continue
        if not _channel_contributed(results, channel_key):
            _append_warning(search_warnings, warning)


def _channel_contributed(results: list[dict], channel_key: str) -> bool:
    """True when any result carries a real score for a hybrid channel.

    Vector-only results never include `asr`/`object` in channel_scores, so this is
    positive proof the channel ran rather than fell back — avoids over-claiming a
    channel before Retrieval's hybrid actually merges it.
    """
    return any(
        (result.get("channel_scores") or {}).get(channel_key) is not None for result in results
    )


def _report_channels(
    request: SearchRequest,
    results: list[dict],
    models_used: list[str],
    search_warnings: list[str],
) -> None:
    """Record which retrieval channels actually ran.

    OCR keeps the W2 warning-based semantics (engine ran when no
    `ocr_data_not_available`). ASR/object are reported only on positive evidence
    (a channel score in results) so a default request does not claim channels that
    Retrieval has not wired yet. See api_contract.md warning/channel semantics.
    """
    if request.filters.use_ocr and "ocr_data_not_available" not in search_warnings:
        _append_warning(models_used, "ocr_bm25")
    if request.filters.use_asr and _channel_contributed(results, "asr"):
        _append_warning(models_used, "asr_bm25")
    if request.filters.use_objects and _channel_contributed(results, "object"):
        _append_warning(models_used, "object_filter")
    if request.filters.use_siglip and _channel_contributed(results, "siglip"):
        _append_warning(models_used, "siglip_faiss")


def _call_hybrid_search(hybrid_search: Any, kwargs: dict[str, Any]) -> list[dict]:
    """Call Retrieval hybrid function with only the kwargs it supports."""
    signature = inspect.signature(hybrid_search)
    if any(param.kind == inspect.Parameter.VAR_KEYWORD for param in signature.parameters.values()):
        return hybrid_search(**kwargs)
    supported_kwargs = {key: value for key, value in kwargs.items() if key in signature.parameters}
    return hybrid_search(**supported_kwargs)


@router.post("/search/similar")
async def search_similar(request: SimilarSearchRequest) -> ApiResponse:
    """POST /api/search/similar - Search by frame anchor."""
    start = time.time()
    engine = get_search_engine()
    video_ids, warnings, scope_error = ScopeService.resolve_search_scope(request)
    if scope_error:
        return ApiResponse(
            success=False,
            data=None,
            message=scope_error,
            meta=_make_meta(start, warnings=[scope_error]),
        )

    from backend.search.similar_search import search_similar as run_similar_search

    results = run_similar_search(
        request.frame_id,
        request.top_k,
        model=request.model,
        video_ids=video_ids,
        engine=engine,
        warnings=warnings,
    )
    return ApiResponse(
        data={
            "anchor_frame_id": request.frame_id,
            "results": results,
        },
        meta=_make_meta(start, models_used=[engine.engine_name], warnings=warnings),
    )


@router.get("/frame/{frame_id}")
async def get_frame(frame_id: str = Path(..., description="Frame ID")) -> ApiResponse:
    """GET /api/frame/{frame_id} - Frame metadata + OCR detail.

    W2: queries ocr_results table for OCR evidence.
    Returns ocr: [] with warning when no data available.
    """
    start = time.time()
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT frame_id, video_id, timestamp, frame_path, thumbnail_path "
            "FROM frames WHERE frame_id = ?",
            (frame_id,),
        ).fetchone()

        ocr_matches: list[dict] = []
        ocr_warning: str | None = None
        asr_matches: list[dict] = []
        asr_warning: str | None = None
        object_matches: list[dict] = []
        object_warning: str | None = None
        neighbor_context: dict | None = None
        neighbor_warning: str | None = None
        if row:
            ocr_matches, ocr_warning = _query_ocr_evidence(conn, frame_id)
            asr_matches, asr_warning = _query_asr_evidence(conn, row["video_id"], row["timestamp"])
            object_matches, object_warning = _query_object_evidence(conn, frame_id)
            neighbor_context, neighbor_warning = _query_neighbor_context(
                conn, row["video_id"], row["timestamp"], frame_id
            )
    finally:
        conn.close()

    if not row:
        return ApiResponse(
            success=False,
            message=f"Frame {frame_id} not found",
            meta=_make_meta(start),
        )

    frame_warnings: list[str] = []
    if not ocr_matches and ocr_warning is None:
        frame_warnings.append("ocr_data_not_available")
    if ocr_warning:
        frame_warnings.append(ocr_warning)
    # ASR/object helpers own their data-missing decision (ASR is per-video with
    # timestamp overlap, so empty != no data); append whatever they report.
    if asr_warning:
        frame_warnings.append(asr_warning)
    if object_warning:
        frame_warnings.append(object_warning)
    # Temporal neighbors are best-effort: only surface a warning on query
    # failure. An empty strip (start/end of video) is valid, not a warning.
    if neighbor_warning:
        frame_warnings.append(neighbor_warning)

    return ApiResponse(
        data={
            "frame_id": row["frame_id"],
            "video_id": row["video_id"],
            "timestamp": row["timestamp"],
            "frame_url": _static_url(row["frame_path"], "frames"),
            "thumbnail_url": _static_url(row["thumbnail_path"], "thumbnails"),
            "ocr": ocr_matches,
            "asr": asr_matches,
            "objects": object_matches,
            "caption": None,
            "neighbors": neighbor_context,
        },
        meta=_make_meta(start, warnings=frame_warnings),
    )


def _query_ocr_evidence(
    conn: Any,
    frame_id: str,
) -> tuple[list[dict], str | None]:
    """Query ocr_results table for a frame. Schema: schema.sql:50-63."""
    try:
        ocr_rows = conn.execute(
            "SELECT text_raw, text_normalized, "
            "bbox_x, bbox_y, bbox_w, bbox_h, "
            "confidence, language "
            "FROM ocr_results WHERE frame_id = ?",
            (frame_id,),
        ).fetchall()
    except Exception:
        logger.exception("Failed to query ocr_results for %s", frame_id)
        return [], "ocr_table_query_failed"

    matches = [
        {
            "text": r["text_raw"],
            "normalized": r["text_normalized"],
            "bbox": [r["bbox_x"], r["bbox_y"], r["bbox_w"], r["bbox_h"]],
            "confidence": r["confidence"],
            "language": r["language"],
        }
        for r in ocr_rows
    ]
    return matches, None


def _query_asr_evidence(
    conn: Any,
    video_id: str,
    timestamp: float | None,
) -> tuple[list[dict], str | None]:
    """Query asr_segments covering a frame timestamp. Schema: schema.sql:68-84.

    ASR is per-video with [start_time, end_time] spans, so an empty result does
    not imply missing data. Returns `asr_data_not_available` only when the video
    has no ASR rows at all.
    """
    try:
        ts = float(timestamp) if timestamp is not None else 0.0
        asr_rows = conn.execute(
            "SELECT transcript, transcript_normalized, start_time, end_time, "
            "confidence, language "
            "FROM asr_segments WHERE video_id = ? "
            "AND start_time <= ? AND end_time >= ? "
            "ORDER BY start_time",
            (video_id, ts, ts),
        ).fetchall()
        if not asr_rows:
            has_any = conn.execute(
                "SELECT 1 FROM asr_segments WHERE video_id = ? LIMIT 1",
                (video_id,),
            ).fetchone()
            return [], None if has_any else "asr_data_not_available"
    except Exception:
        logger.exception("Failed to query asr_segments for %s", video_id)
        return [], "asr_table_query_failed"

    matches = [
        {
            "transcript": r["transcript"],
            "normalized": r["transcript_normalized"],
            "start_time": r["start_time"],
            "end_time": r["end_time"],
            "confidence": r["confidence"],
            "language": r["language"],
        }
        for r in asr_rows
    ]
    return matches, None


def _query_object_evidence(
    conn: Any,
    frame_id: str,
) -> tuple[list[dict], str | None]:
    """Query objects table for a frame. Schema: schema.sql:85-104.

    One row per detected instance; counts derive from COUNT(*) at query time.
    """
    try:
        object_rows = conn.execute(
            "SELECT label, bbox_x, bbox_y, bbox_w, bbox_h, "
            "confidence, color_primary, area_ratio, position "
            "FROM objects WHERE frame_id = ?",
            (frame_id,),
        ).fetchall()
    except Exception:
        logger.exception("Failed to query objects for %s", frame_id)
        return [], "objects_table_query_failed"

    if not object_rows:
        return [], "object_data_not_available"

    matches = [
        {
            "label": r["label"],
            "bbox": [r["bbox_x"], r["bbox_y"], r["bbox_w"], r["bbox_h"]],
            "confidence": r["confidence"],
            "color_primary": r["color_primary"],
            "area_ratio": r["area_ratio"],
            "position": r["position"],
        }
        for r in object_rows
    ]
    return matches, None


def _neighbor_dict(row: Any) -> dict:
    """Map a frames row to a NeighborFrame dict (api_contract.md §5)."""
    return {
        "frame_id": row["frame_id"],
        "video_id": row["video_id"],
        "timestamp": row["timestamp"],
        "thumbnail_url": _static_url(row["thumbnail_path"], "thumbnails"),
        "shot_id": row["shot_id"],
    }


def _query_neighbor_context(
    conn: Any,
    video_id: str,
    timestamp: float | None,
    current_frame_id: str,
) -> tuple[dict | None, str | None]:
    """Build temporal neighbor strip for /api/frame. Schema: schema.sql:26-43.

    Returns up to 5 frames before/after the anchor in the same video, ordered by
    ascending timestamp, plus the anchor as `current`. Uses idx_frames_timestamp
    (video_id, timestamp). `is_shot_boundary_before` is set True when a frame's
    `shot_id` differs from the previous frame in the strip (both known).

    Start/end of video legitimately yield fewer than 5 neighbors (not a warning).
    Returns (None, "neighbors_query_failed") only on a query error.
    """
    try:
        ts = float(timestamp) if timestamp is not None else 0.0
        cols = "frame_id, video_id, timestamp, thumbnail_path, shot_id"
        before_rows = conn.execute(
            f"SELECT {cols} FROM frames WHERE video_id = ? AND timestamp < ? "
            "ORDER BY timestamp DESC LIMIT 5",
            (video_id, ts),
        ).fetchall()
        current_row = conn.execute(
            f"SELECT {cols} FROM frames WHERE frame_id = ?",
            (current_frame_id,),
        ).fetchone()
        after_rows = conn.execute(
            f"SELECT {cols} FROM frames WHERE video_id = ? AND timestamp > ? "
            "ORDER BY timestamp ASC LIMIT 5",
            (video_id, ts),
        ).fetchall()
    except Exception:
        logger.exception("Failed to query neighbors for %s", current_frame_id)
        return None, "neighbors_query_failed"

    if current_row is None:
        return None, None

    before = [_neighbor_dict(r) for r in reversed(before_rows)]  # ascending
    current = _neighbor_dict(current_row)
    after = [_neighbor_dict(r) for r in after_rows]

    # Shot boundary: compare each item to its predecessor across the full strip.
    strip = before + [current] + after
    for i in range(1, len(strip)):
        prev_shot = strip[i - 1].get("shot_id")
        cur_shot = strip[i].get("shot_id")
        if prev_shot is not None and cur_shot is not None and prev_shot != cur_shot:
            strip[i]["is_shot_boundary_before"] = True

    return {"before": before, "current": current, "after": after}, None


def _resolve_video_preview(
    conn: Any,
    video_id: str,
    t: float,
    window: float,
) -> tuple[dict | None, str | None]:
    """Resolve a playable static URL + seek window for a video (api_contract §6).

    Prefers the clipped release file (`data/raw/<release>_clipped/<filename>`) so
    playback scope matches the indexed frames; falls back to `videos.filepath`.
    Returns (None, None) when the video row is missing and
    (None, "video_file_not_available") when no playable file exists on disk.
    """
    row = conn.execute(
        "SELECT filename, filepath, duration FROM videos WHERE video_id = ?",
        (video_id,),
    ).fetchone()
    if not row:
        return None, None

    video_root = PathLib(settings.video_dir)
    clipped = video_root / f"{settings.dataset_release}_clipped" / row["filename"]
    raw = PathLib(row["filepath"]) if row["filepath"] else None
    chosen: PathLib | None = None
    if clipped.exists():
        chosen = clipped
    elif raw is not None and raw.exists():
        chosen = raw
    if chosen is None:
        return None, "video_file_not_available"

    try:
        relative = chosen.resolve().relative_to(video_root.resolve()).as_posix()
    except ValueError:
        return None, "video_file_not_available"

    start = max(0.0, float(t))
    end = start + max(0.0, float(window))
    duration = row["duration"]
    if duration is not None:
        end = min(end, float(duration))
        start = min(start, float(duration))
    return {"video_url": f"/videos/{relative}", "start": start, "end": end}, None


@router.get("/video/{video_id}/preview")
async def get_video_preview(
    video_id: str = Path(..., description="Video ID"),
    t: float = 0.0,
    range: float = 10.0,  # noqa: A002 - query param name fixed by api_contract §6
) -> ApiResponse:
    """GET /api/video/{video_id}/preview - Static playback URL + seek window (W4).

    UI depends only on `video_url`, `start`, `end` (api_contract §6). On any
    miss the response is success=false so the UI falls back to its configured
    static template without crashing.
    """
    start_ts = time.time()
    conn = get_connection()
    try:
        data, warning = _resolve_video_preview(conn, video_id, t, range)
    finally:
        conn.close()

    if data is None:
        message = (
            f"Video {video_id} not found" if warning is None else f"No playable file for {video_id}"
        )
        return ApiResponse(
            success=False,
            data=None,
            message=message,
            meta=_make_meta(start_ts, warnings=[warning] if warning else []),
        )

    return ApiResponse(data=data, meta=_make_meta(start_ts))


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
