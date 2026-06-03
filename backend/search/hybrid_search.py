"""Hybrid OpenCLIP + OCR BM25 retrieval for W2."""

from __future__ import annotations

from typing import Any

from backend.search.ocr_search import OcrIndexUnavailable, search_ocr
from backend.search.provider import get_search_engine
from backend.utils.text_normalization import tokenize_query

RRF_K = 60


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


def _merge_evidence(target: dict[str, Any], incoming: dict[str, Any]) -> None:
    target_evidence = target.setdefault("evidence", {})
    incoming_evidence = incoming.get("evidence") or {}
    for key, value in incoming_evidence.items():
        if isinstance(value, list):
            target_evidence.setdefault(key, [])
            target_evidence[key].extend(value)
        elif key not in target_evidence:
            target_evidence[key] = value


def _add_result(
    merged: dict[str, dict[str, Any]],
    result: dict[str, Any],
    channel: str,
    rank: int,
) -> None:
    frame_id = result["frame_id"]
    contribution = 1.0 / (RRF_K + rank)
    if frame_id not in merged:
        item = dict(result)
        item["channel_scores"] = dict(result.get("channel_scores") or {})
        item["evidence"] = dict(result.get("evidence") or {})
        item["_rrf_score"] = contribution
        item["_best_rank"] = {channel: rank}
        merged[frame_id] = item
        return

    item = merged[frame_id]
    item["_rrf_score"] += contribution
    item["_best_rank"][channel] = min(item["_best_rank"].get(channel, rank), rank)
    item.setdefault("channel_scores", {}).update(result.get("channel_scores") or {})
    _merge_evidence(item, result)


def _finalize(merged: dict[str, dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
    ranked = sorted(
        merged.values(),
        key=lambda item: (item["_rrf_score"], -min(item["_best_rank"].values())),
        reverse=True,
    )
    results = []
    for rank, item in enumerate(ranked[:top_k], start=1):
        item = dict(item)
        item["rank"] = rank
        item["score"] = float(item.pop("_rrf_score"))
        item.pop("_best_rank", None)
        results.append(item)
    return results


def hybrid_search(
    query: str,
    query_vi: str | None = None,
    query_en: str | None = None,
    query_variants_en: list[str] | None = None,
    vector_query: str | None = None,
    ocr_keywords: list[str] | None = None,
    top_k: int = 20,
    video_ids: list[str] | None = None,
    filters: dict | None = None,
    vector_engine=None,
    warnings: list[str] | None = None,
) -> list[dict]:
    """Run vector + OCR channels and fuse with reciprocal rank fusion."""
    if filters and filters.get("use_ocr") is False:
        engine = vector_engine or get_search_engine()
        return engine.search_by_text(
            _pick_vector_query(query, query_en, query_variants_en, vector_query),
            top_k,
            video_ids=video_ids,
        )

    engine = vector_engine or get_search_engine()
    search_k = max(top_k * 3, top_k)
    vector_results = engine.search_by_text(
        _pick_vector_query(query, query_en, query_variants_en, vector_query),
        search_k,
        video_ids=video_ids,
    )

    keywords = _pick_ocr_keywords(query, query_vi, ocr_keywords)
    try:
        ocr_results = search_ocr(keywords, search_k, video_ids=video_ids) if keywords else []
    except OcrIndexUnavailable:
        _append_warning(warnings, "ocr_data_not_available")
        return vector_results[:top_k]

    merged: dict[str, dict[str, Any]] = {}
    for rank, result in enumerate(vector_results, start=1):
        _add_result(merged, result, "openclip", rank)
    for rank, result in enumerate(ocr_results, start=1):
        _add_result(merged, result, "ocr", rank)

    return _finalize(merged, top_k)
