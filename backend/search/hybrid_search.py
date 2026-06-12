"""Hybrid retrieval orchestration for W2/W3 channels."""

from __future__ import annotations

from backend.search.asr_search import AsrIndexUnavailable, search_asr
from backend.search.fusion import DEFAULT_RRF_K, rrf_fuse
from backend.search.object_filter import ObjectIndexUnavailable, filter_by_objects
from backend.search.ocr_search import OcrIndexUnavailable, search_ocr
from backend.search.provider import get_search_engine
from backend.utils.text_normalization import tokenize_query


def _append_warning(warnings: list[str] | None, warning: str) -> None:
    if warnings is not None and warning not in warnings:
        warnings.append(warning)


def _pick_vector_query(
    query: str,
    query_en: str | None,
    query_variants_en: list[str] | None,
    vector_query: str | None,
) -> str:
    if vector_query:
        return vector_query
    if query_en:
        return query_en
    if query_variants_en:
        return query_variants_en[0]
    return query


def _pick_ocr_keywords(
    query: str,
    query_vi: str | None,
    ocr_keywords: list[str] | None,
) -> list[str]:
    if ocr_keywords:
        return [keyword for keyword in ocr_keywords if keyword and keyword.strip()]
    source = query_vi or query
    tokens = tokenize_query(source)
    if source and len(source.strip()) >= 2:
        return [source, *tokens]
    return tokens


def _pick_asr_keywords(
    query: str,
    query_vi: str | None,
    asr_keywords: list[str] | None,
) -> list[str]:
    if asr_keywords:
        return [keyword for keyword in asr_keywords if keyword and keyword.strip()]
    source = query_vi or query
    tokens = tokenize_query(source)
    if source and len(source.strip()) >= 2:
        return [source, *tokens]
    return tokens


def _pick_object_filters(
    objects: list[dict] | None,
    filters: dict | None,
) -> list[dict]:
    filters = filters or {}
    criteria = [dict(item) for item in (objects or filters.get("objects") or []) if item]
    colors = [color for color in (filters.get("colors") or []) if color]
    if not colors:
        return criteria
    if not criteria:
        return [{"colors": colors}]
    for criterion in criteria:
        if not (
            criterion.get("color") or criterion.get("colors") or criterion.get("color_primary")
        ):
            criterion["colors"] = colors
    return criteria


def hybrid_search(
    query: str,
    query_vi: str | None = None,
    query_en: str | None = None,
    query_variants_en: list[str] | None = None,
    vector_query: str | None = None,
    ocr_keywords: list[str] | None = None,
    asr_keywords: list[str] | None = None,
    objects: list[dict] | None = None,
    top_k: int = 20,
    video_ids: list[str] | None = None,
    filters: dict | None = None,
    vector_engine=None,
    warnings: list[str] | None = None,
) -> list[dict]:
    """Run enabled retrieval channels and fuse with reciprocal rank fusion.

    Channel defaults when ``filters`` is not provided (direct call without a
    ``SearchFilters`` object): ``use_ocr=True``, ``use_asr=False``,
    ``use_objects=False``.  This differs from the API-level default where
    ``SearchFilters`` has all three channels set to ``True``.  Callers going
    through the API always pass a fully-populated ``filters`` dict, so the
    internal defaults only apply to unit tests and ad-hoc direct calls.
    """
    filters = filters or {}
    engine = vector_engine or get_search_engine()
    search_k = max(top_k * 3, top_k)
    vector_results = engine.search_by_text(
        _pick_vector_query(query, query_en, query_variants_en, vector_query),
        search_k,
        video_ids=video_ids,
    )
    channel_results: dict[str, list[dict]] = {
        "openclip": vector_results,
        "caption": [],
    }

    if filters.get("use_ocr", True):
        keywords = _pick_ocr_keywords(query, query_vi, ocr_keywords)
        try:
            channel_results["ocr"] = (
                search_ocr(keywords, search_k, video_ids=video_ids) if keywords else []
            )
        except OcrIndexUnavailable:
            _append_warning(warnings, "ocr_data_not_available")
            channel_results["ocr"] = []

    if filters.get("use_asr", False):
        keywords = _pick_asr_keywords(query, query_vi, asr_keywords)
        try:
            channel_results["asr"] = (
                search_asr(keywords, search_k, video_ids=video_ids) if keywords else []
            )
        except AsrIndexUnavailable:
            _append_warning(warnings, "asr_data_not_available")
            channel_results["asr"] = []

    if filters.get("use_objects", False):
        object_filters = _pick_object_filters(objects, filters)
        try:
            channel_results["object"] = (
                filter_by_objects(object_filters, search_k, video_ids=video_ids)
                if object_filters
                else []
            )
        except ObjectIndexUnavailable:
            _append_warning(warnings, "object_data_not_available")
            channel_results["object"] = []

    return rrf_fuse(channel_results, top_k=top_k, k=DEFAULT_RRF_K)
