"""Pydantic request/response models for V-MARS API.

Bám theo docs/Architecture/api_contract.md.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

# --- Common Types ---


class SearchFilters(BaseModel):
    """Search filter options."""

    use_openclip: bool = True
    use_siglip: bool = False
    # W5 §3.1 (leader_w5_system_review_fix_contract): default = openclip-only until
    # RT-P1-1 gate passes (weighted p@10 >= vector_only); re-enable per-channel after
    # benchmark confirms net gain.
    use_ocr: bool = False
    use_asr: bool = False
    use_objects: bool = False
    use_caption: bool = False
    use_rerank: bool = False
    fusion_method: Literal["auto", "rrf", "weighted"] = "auto"
    # Tier 0 T0.1 (W4): "frame" scores 1 candidate image (KIS, low latency),
    # "clip" scores a 3-5 frame window (event/causal). Only effective when
    # use_rerank=true; consumed by rerank.py (LLM) via hybrid kwargs. Documented
    # in api_contract.md §2 SearchFilters; field was missing here pre-W4 (drift).
    rerank_mode: Literal["frame", "clip"] = "frame"
    scope_id: str | None = None
    video_ids: list[str] = Field(default_factory=list)
    time_range: dict[str, float | None] = Field(
        default_factory=lambda: {"start": None, "end": None}
    )
    objects: list[dict[str, Any]] = Field(default_factory=list)
    colors: list[str] = Field(default_factory=list)
    top_k: int = 50


class SearchResult(BaseModel):
    """Single search result item."""

    frame_id: str
    video_id: str
    timestamp: float
    rank: int
    score: float
    thumbnail_url: str = ""
    frame_url: str | None = None
    channel_scores: dict[str, float | None] = Field(default_factory=dict)
    evidence: dict[str, Any] = Field(default_factory=dict)


class ApiMeta(BaseModel):
    """Response metadata."""

    query_time_ms: int = 0
    request_id: str = "req_mock"
    models_used: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ApiResponse(BaseModel):
    """Standard API response envelope."""

    success: bool = True
    data: Any = None
    message: str = ""
    meta: ApiMeta = Field(default_factory=ApiMeta)


# --- Search ---


class SearchRequest(BaseModel):
    """POST /api/search request body."""

    query: str
    query_vi: str | None = None
    query_en: str | None = None
    query_variants_en: list[str] = Field(default_factory=list)
    ocr_keywords: list[str] = Field(default_factory=list)
    asr_keywords: list[str] = Field(default_factory=list)
    query_type: str | None = None
    top_k: int = 50
    filters: SearchFilters = Field(default_factory=SearchFilters)
    mode: str = "manual"


class SimilarSearchRequest(BaseModel):
    """POST /api/search/similar request body."""

    frame_id: str
    top_k: int = 50
    model: str = "openclip"
    scope_id: str | None = None
    video_ids: list[str] = Field(default_factory=list)


# --- Submit ---


class SubmitRequest(BaseModel):
    """POST /api/submit request body."""

    batch_id: str | None = None
    query_id: str = ""
    query_type: str = "unknown"
    query_text: str
    dataset_scope: str = "all"
    frame_id: str
    video_id: str
    timestamp: float = 0.0
    answer_text: str | None = None
    method: str = "manual"
    confidence: float = 0.0
    adapter: str | None = None
    config_version: str | None = None
    index_version: str | None = None


# --- Query Batch ---


class QueryBatchImportRequest(BaseModel):
    """POST /api/query-batch/import request body."""

    source_type: str = "csv"
    source_path: str
    batch_id: str
    default_scope_id: str = "all"


class SelectedAnswer(BaseModel):
    """Answer selection payload."""

    type: str = "kis"
    video_id: str | None = None
    frame_id: str | None = None
    timestamp: float | None = None
    answer_text: str | None = None
    evidence_frame_id: str | None = None


class QuerySelectionRequest(BaseModel):
    """PATCH /api/query/{query_id}/selection request body."""

    batch_id: str
    selected_answer: SelectedAnswer
    confidence: float = 0.0
    notes: str = ""


# --- Submission Export/Validate ---


class SubmissionExportRequest(BaseModel):
    """POST /api/submission/export request body."""

    batch_id: str
    adapter: str = "generic_csv"
    output_path: str = ""
    include_confidence: bool = True


class SubmissionValidateRequest(BaseModel):
    """POST /api/submission/validate request body."""

    adapter: str = "generic_csv"
    file: str
    batch_id: str = ""
