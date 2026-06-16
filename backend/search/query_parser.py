"""W3 QueryPlan parser for Vietnamese multimedia retrieval queries."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any

from backend.search.query_parser_rules import (
    ANSWER_MODES,
    QUERY_TYPES,
    build_search_strategy,
    dedupe,
    detect_query_type,
    extract_objects_and_attributes,
    infer_action,
    infer_answer_mode,
    infer_scene,
    infer_temporal_hint,
    translation_degraded,
)
from backend.utils.translation import (
    extract_asr_keywords,
    extract_ocr_keywords,
    generate_query_variants,
    translate_vi_to_en,
    translation_coverage,
)

PROMPT_TEMPLATE = """Bạn là query parser cho hệ thống tìm kiếm video/ảnh V-MARS.
Phân tích query thành JSON hợp lệ, không markdown.
Query: {query}
Scope ID: {scope_id}
Fields: original_query, query_vi, query_en, query_variants, query_variants_en,
ocr_keywords, objects, object_counts, attributes, scene, action, temporal_hint,
query_type, answer_mode, scope_id, search_strategy, parse_method, parse_warnings.
Allowed query_type: kis|qa|temporal|visual|ocr|asr|object|mixed|unknown.
Allowed answer_mode: frame|text|segment.
"""


def parse_query(query_vi: str, scope_id: str = "all") -> dict[str, Any]:
    """Parse a Vietnamese query into the W3 QueryPlan schema.

    External Gemini parsing is disabled by default. Set ENABLE_EXTERNAL_API=true
    and provide GEMINI_API_KEY or GOOGLE_API_KEY to try the API path; otherwise
    the deterministic regex fallback is used.
    """
    query = " ".join((query_vi or "").strip().split())
    if _external_api_enabled():
        api_plan = _parse_with_gemini(query, scope_id)
        if api_plan:
            return _normalize_plan(api_plan, query, scope_id, "gemini_api")
    return _parse_with_regex(query, scope_id)


def build_search_payload(query_vi: str, scope_id: str = "all") -> dict[str, Any]:
    """Return API-compatible search fields for Leader-owned /api/search wiring."""
    plan = parse_query(query_vi, scope_id=scope_id)
    return {
        "query_vi": plan["query_vi"],
        "query_en": plan["query_en"],
        "query_variants_en": plan["query_variants_en"],
        "ocr_keywords": plan["ocr_keywords"],
        "asr_keywords": plan["asr_keywords"],
        "objects": plan["objects"],
        "scope_id": plan["scope_id"],
        "query_plan": plan,
    }


def _parse_with_regex(query: str, scope_id: str) -> dict[str, Any]:
    query_en = translate_vi_to_en(query)
    variants = _ensure_variants(query, query_en)
    ocr_keywords = extract_ocr_keywords(query)
    asr_keywords = extract_asr_keywords(query)
    query_type, matched_types = detect_query_type(query, ocr_keywords)
    answer_mode = infer_answer_mode(query_type, matched_types)
    objects, object_counts, attributes = extract_objects_and_attributes(query)
    warnings = [] if query else ["empty_query"]
    if translation_degraded(query_en):
        warnings.append("translation_degraded")
    # W5-F-3 (P0-5): detect silent VI→EN failure when coverage < 0.6.
    _COVERAGE_THRESHOLD = 0.6
    if translation_coverage(query, query_en) < _COVERAGE_THRESHOLD:
        warnings.append("translation_low_coverage")
    if query_type == "mixed":
        warnings.append("multi_signal_query")
    return {
        "original_query": query,
        "query_vi": query,
        "query_en": query_en,
        "query_variants": variants,
        "query_variants_en": variants,
        "ocr_keywords": ocr_keywords,
        "asr_keywords": asr_keywords,
        "objects": objects,
        "object_counts": object_counts,
        "attributes": attributes,
        "scene": infer_scene(query),
        "action": infer_action(query),
        "temporal_hint": infer_temporal_hint(query),
        "query_type": query_type,
        "answer_mode": answer_mode,
        "scope_id": scope_id or "all",
        "search_strategy": _strategy_with_answer_mode(query_type, answer_mode),
        "parse_method": "regex_fallback",
        "parse_warnings": warnings,
    }


def _parse_with_gemini(query: str, scope_id: str) -> dict[str, Any] | None:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return None
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").removeprefix("models/")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    request = urllib.request.Request(
        url,
        data=json.dumps(
            {
                "contents": [
                    {"parts": [{"text": PROMPT_TEMPLATE.format(query=query, scope_id=scope_id)}]}
                ]
            }
        ).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
        raw_text = body["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(_strip_json_fence(raw_text))
    except (OSError, json.JSONDecodeError, KeyError, IndexError, TypeError, ValueError):
        return None


def _normalize_plan(
    plan: dict[str, Any],
    query: str,
    scope_id: str,
    parse_method: str,
) -> dict[str, Any]:
    fallback = _parse_with_regex(query, scope_id)
    normalized = dict(fallback)
    normalized.update({key: value for key, value in plan.items() if value not in (None, "", [])})
    normalized["original_query"] = str(normalized.get("original_query") or query)
    normalized["query_vi"] = str(normalized.get("query_vi") or query)
    normalized["query_en"] = str(normalized.get("query_en") or fallback["query_en"])
    normalized["query_variants"] = _ensure_variants(
        query, normalized["query_en"], normalized.get("query_variants")
    )
    normalized["query_variants_en"] = _ensure_variants(
        query,
        normalized["query_en"],
        normalized.get("query_variants_en") or normalized["query_variants"],
    )
    normalized["ocr_keywords"] = dedupe([str(item) for item in normalized.get("ocr_keywords", [])])
    normalized["asr_keywords"] = dedupe([str(item) for item in normalized.get("asr_keywords", [])])
    normalized["objects"] = dedupe([str(item) for item in normalized.get("objects", [])])
    normalized["object_counts"] = dict(normalized.get("object_counts") or {})
    normalized["attributes"] = dict(normalized.get("attributes") or {})
    normalized["query_type"] = _valid_choice(
        str(normalized.get("query_type")), QUERY_TYPES, fallback["query_type"]
    )
    normalized["answer_mode"] = _valid_choice(
        str(normalized.get("answer_mode")), ANSWER_MODES, fallback["answer_mode"]
    )
    normalized["scope_id"] = str(normalized.get("scope_id") or scope_id or "all")
    normalized["search_strategy"] = _strategy_with_answer_mode(
        normalized["query_type"], normalized["answer_mode"]
    )
    normalized["temporal_hint"] = str(
        normalized.get("temporal_hint") or fallback.get("temporal_hint") or ""
    )
    normalized["parse_method"] = parse_method
    normalized["parse_warnings"] = dedupe(
        [str(item) for item in normalized.get("parse_warnings", [])]
    )
    return normalized


def _ensure_variants(
    query: str,
    query_en: str,
    variants: list[str] | None = None,
) -> list[str]:
    candidates = [str(item) for item in (variants or [])]
    candidates = candidates or generate_query_variants(query, query_en)
    if query_en:
        candidates.insert(0, query_en)
    candidates = dedupe(candidates)
    return candidates[:5]


def _strategy_with_answer_mode(query_type: str, answer_mode: str) -> dict[str, Any]:
    strategy = build_search_strategy(query_type)
    if answer_mode == "text":
        strategy["boost_visual"] = min(float(strategy["boost_visual"]), 0.5)
    return strategy


def _valid_choice(value: str, allowed: set[str], fallback: str) -> str:
    return value if value in allowed else fallback


def _external_api_enabled() -> bool:
    return os.getenv("ENABLE_EXTERNAL_API", "false").lower() == "true"


def _strip_json_fence(text: str) -> str:
    return re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.I).strip()
