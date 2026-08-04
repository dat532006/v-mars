"""Hybrid retrieval orchestration for W2-W4 channels."""

from __future__ import annotations

from backend.search.asr_search import AsrIndexUnavailable, search_asr
from backend.search.fusion import DEFAULT_RRF_K, fuse_channel_results
from backend.search.object_filter import ObjectIndexUnavailable, filter_by_objects
from backend.search.ocr_search import OcrIndexUnavailable, search_ocr
from backend.search.provider import get_search_engine
from backend.utils.text_normalization import strip_accents, tokenize_query

FALLBACK_KEYWORD_LIMIT = 6
FALLBACK_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "at",
    "be",
    "by",
    "cac",
    "cho",
    "co",
    "cua",
    "den",
    "for",
    "from",
    "in",
    "is",
    "khi",
    "la",
    "mot",
    "nay",
    "nhung",
    "of",
    "on",
    "tai",
    "that",
    "the",
    "this",
    "to",
    "trong",
    "tren",
    "tu",
    "va",
    "voi",
    "with",
}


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
        return _clean_explicit_keywords(ocr_keywords)
    return _fallback_keywords(query_vi or query)


def _pick_asr_keywords(
    query: str,
    query_vi: str | None,
    asr_keywords: list[str] | None,
) -> list[str]:
    if asr_keywords:
        return _clean_explicit_keywords(asr_keywords)
    return _fallback_keywords(query_vi or query)


def _clean_explicit_keywords(keywords: list[str]) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for keyword in keywords:
        value = str(keyword).strip()
        if not value or value in seen:
            continue
        seen.add(value)
        cleaned.append(value)
    return cleaned


def _fallback_keywords(source: str | None) -> list[str]:
    keywords: list[str] = []
    seen: set[str] = set()
    for token in tokenize_query(source, min_len=3):
        normalized = strip_accents(token)
        if not normalized or normalized in FALLBACK_STOPWORDS or normalized in seen:
            continue
        seen.add(normalized)
        keywords.append(token)
        if len(keywords) >= FALLBACK_KEYWORD_LIMIT:
            break
    return keywords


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
    query_type: str | None = None,
    search_strategy: dict | None = None,
    top_k: int = 20,
    video_ids: list[str] | None = None,
    filters: dict | None = None,
    vector_engine=None,
    warnings: list[str] | None = None,
) -> list[dict]:
    """Run enabled retrieval channels and fuse with the configured strategy.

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
    picked_vector_query = _pick_vector_query(query, query_en, query_variants_en, vector_query)
    channel_results: dict[str, list[dict]] = {"caption": []}

    if filters.get("use_openclip", True):
        channel_results["openclip"] = engine.search_by_text(
            picked_vector_query,
            search_k,
            video_ids=video_ids,
        )

    if filters.get("use_siglip", False):
        siglip_search = getattr(engine, "search_siglip_by_text", None)
        siglip_available = bool(getattr(engine, "siglip_available", False))
        if callable(siglip_search) and siglip_available:
            channel_results["siglip"] = siglip_search(
                picked_vector_query,
                search_k,
                video_ids=video_ids,
            )
        else:
            _append_warning(warnings, "siglip_data_not_available")
            channel_results["siglip"] = []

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

    return fuse_channel_results(
        channel_results,
        top_k=top_k,
        method=str(filters.get("fusion_method") or "auto"),
        query_type=query_type,
        search_strategy=search_strategy,
        rrf_k=DEFAULT_RRF_K,
    )
