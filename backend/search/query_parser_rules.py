"""Regex fallback rules for W3 QueryPlan parsing."""

from __future__ import annotations

import re
from typing import Any

from backend.search.query_parser_lexicon import (
    ACTION_PAIRS,
    COLOR_MAP,
    NUMBER_WORDS,
    OBJECT_MAP,
    RESIDUAL_VI_TOKENS,
    SCENE_PAIRS,
)
from backend.utils.translation import extract_ocr_keywords

QUERY_TYPES = {"kis", "qa", "temporal", "visual", "ocr", "asr", "object", "mixed", "unknown"}
ANSWER_MODES = {"frame", "text", "segment"}
OCR_RE = re.compile(r"\b(chữ|biển|text|logo|dòng chữ|signboard|caption)\b", re.I)
# W5-F-5 (P1-2): explicit OCR cue required before proper-noun/ALLCAPS can flip query_type to "ocr".
# Without this cue a query like "phố cổ Hà Nội" was misclassified as ocr due to Title-case tokens.
OCR_CUE_RE = re.compile(
    r"\b(chữ|biển|logo|text|dòng\s+chữ|tiêu\s+đề|sign|caption|signboard)\b", re.I
)
ASR_RE = re.compile(
    r"\b(nói|nói về|đề cập|phát biểu|âm thanh|nghe|thuyết minh|voice|audio|speech)\b",
    re.I,
)
TEMPORAL_RE = re.compile(
    r"\b(khi|lúc|thời điểm|sau khi|trước khi|chuỗi|đoạn|timeline|sequence)\b",
    re.I,
)
QA_RE = re.compile(
    r"\b(là gì|bao nhiêu|ở đâu|khi nào|ai|gì|why|what|where|when|who|how many)\b",
    re.I,
)
KIS_RE = re.compile(
    r"\b(tìm|frame nào|khung hình nào|khung hình|video nào|timestamp|thời gian nào|find)\b",
    re.I,
)
TITLE_OR_ALLCAPS_RE = re.compile(r"\b[A-ZĐ][A-Za-zĐđ0-9]*(?:\s+[A-ZĐ][A-Za-zĐđ0-9]*){0,3}\b")
TEMPORAL_HINT_RE = re.compile(r"\b(sau khi|trước khi|khi|lúc|thời điểm|chuỗi|đoạn)\b[^,.;]*", re.I)
MIXED_VISUAL_CONTEXT_RE = re.compile(
    r"\b(biển hiệu|màu|đỏ|xanh|trắng|đen|tòa nhà|cao tầng|trưng bày)\b",
    re.I,
)


def dedupe(items: list[str]) -> list[str]:
    """Deduplicate non-empty strings while preserving order."""
    out: list[str] = []
    seen: set[str] = set()
    for item in items:
        clean = re.sub(r"\s+", " ", item.strip())
        key = clean.lower()
        if clean and key not in seen:
            out.append(clean)
            seen.add(key)
    return out


def detect_query_type(query: str, ocr_keywords: list[str] | None = None) -> tuple[str, list[str]]:
    """Detect query_type using contract-approved regex fallback rules."""
    ocr_terms = ocr_keywords if ocr_keywords is not None else extract_ocr_keywords(query)
    # W5-F-5 (P1-2): PROTECTED_TERM/Title-or-ALLCAPS alone must NOT flip to "ocr".
    # Only promote to ocr when an explicit OCR cue word (chữ/biển/logo/text/…) is also present.
    _has_ocr_cue = bool(OCR_CUE_RE.search(query))
    checks = [
        (
            "ocr",
            OCR_RE.search(query)
            or (ocr_terms and _has_ocr_cue)
            or (_has_title_or_allcaps(query) and _has_ocr_cue),
        ),
        ("asr", ASR_RE.search(query)),
        ("object", _has_object_signal(query)),
        ("temporal", TEMPORAL_RE.search(query)),
        ("qa", QA_RE.search(query)),
        ("kis", KIS_RE.search(query)),
    ]
    matched = dedupe([name for name, ok in checks if ok])
    if ("ocr" in matched or "temporal" in matched) and _has_mixed_visual_context(query):
        matched = dedupe([*matched, "visual"])
    # W5-F-5 (P1-2): object queries with rich display/scene context are also mixed.
    # Use a separate re-check that excludes bare color matches (e.g. "xe máy đỏ" stays "object").
    elif "object" in matched and _has_display_scene_context(query):
        matched = dedupe([*matched, "visual"])
    if len(matched) >= 2:
        return "mixed", matched
    if len(matched) == 1:
        return matched[0], matched
    # W5-F-6 (P1-3): never emit "unknown" for a non-empty query; fall through to "visual".
    # "unknown" only for truly empty/whitespace-only input (no fusion preset needed).
    return ("visual", ["visual"]) if query.strip() else ("unknown", [])


def infer_answer_mode(query_type: str, matched_types: list[str]) -> str:
    """Infer answer mode from query_type and matched component types."""
    if query_type == "qa" or "qa" in matched_types:
        return "text"
    if query_type == "temporal" or "temporal" in matched_types:
        return "segment"
    return "frame"


def build_search_strategy(query_type: str) -> dict[str, Any]:
    """Build default channel boosts for M09 hybrid retrieval."""
    strategies: dict[str, dict[str, Any]] = {
        "visual": _boosts(1.5, 0.0, 0.0, 0.5),
        "ocr": _boosts(0.5, 2.5, 0.0, 0.0),
        "asr": _boosts(0.5, 0.0, 2.5, 0.0),
        "object": _boosts(1.0, 0.0, 0.0, 2.0),
        "mixed": _boosts(1.0, 1.5, 0.5, 1.0),
        "temporal": _boosts(1.0, 0.5, 0.5, 0.5),
        "qa": _boosts(0.5, 1.0, 1.0, 0.5),
        "unknown": _boosts(1.0, 1.0, 1.0, 1.0),
        "kis": _boosts(1.0, 0.5, 0.0, 0.5),
    }
    strategy = dict(strategies.get(query_type, strategies["unknown"]))
    strategy["use_vlm_rerank"] = False
    return strategy


def extract_objects_and_attributes(query: str) -> tuple[list[str], dict[str, int], dict[str, str]]:
    """Extract simple objects, counts, and visual attributes from a Vietnamese query."""
    objects: list[str] = []
    counts: dict[str, int] = {}
    attributes: dict[str, str] = {}
    lower = query.lower()
    for term, obj in sorted(OBJECT_MAP.items(), key=lambda item: len(item[0]), reverse=True):
        if re.search(rf"(?<!\w){re.escape(term.lower())}(?!\w)", lower):
            objects.append(obj)
    for color_vi, color_en in COLOR_MAP.items():
        if re.search(rf"(?<!\w){re.escape(color_vi)}(?!\w)", lower):
            attributes["color"] = color_en
            break
    for number_text, object_text in _iter_count_object_pairs(lower):
        obj = OBJECT_MAP.get(object_text.lower())
        if obj:
            counts[obj] = number_text
            objects.append(obj)
    return dedupe(objects), counts, attributes


def infer_scene(query: str) -> str:
    """Infer a lightweight scene label for logs/routing."""
    return _first_match(query, SCENE_PAIRS)


def infer_action(query: str) -> str:
    """Infer a lightweight action label for logs/routing."""
    return _first_match(query, ACTION_PAIRS)


def infer_temporal_hint(query: str) -> str:
    """Extract a shallow temporal cue for segment-oriented routing."""
    match = TEMPORAL_HINT_RE.search(query)
    return re.sub(r"\s+", " ", match.group(0)).strip() if match else ""


def translation_degraded(query_en: str) -> bool:
    """Return True when offline translation still contains Vietnamese residue."""
    tokens = re.findall(r"[^\W_]+", query_en.lower(), flags=re.UNICODE)
    return any(token in RESIDUAL_VI_TOKENS for token in tokens)


def _boosts(visual: float, ocr: float, asr: float, obj: float) -> dict[str, float]:
    return {"boost_visual": visual, "boost_ocr": ocr, "boost_asr": asr, "boost_object": obj}


def _first_match(query: str, pairs: list[tuple[str, str]]) -> str:
    lower = query.lower()
    return next((value for term, value in pairs if term in lower), "")


DISPLAY_SCENE_RE = re.compile(r"\b(biển\s+hiệu|tòa\s+nhà|cao\s+tầng|trưng\s+bày)\b", re.I)


def _has_mixed_visual_context(query: str) -> bool:
    """Detect visual context strong enough to make OCR/temporal queries mixed."""
    return bool(MIXED_VISUAL_CONTEXT_RE.search(query))


def _has_display_scene_context(query: str) -> bool:
    """Detect rich scene/display context (not just bare color) to upgrade object→mixed."""
    return bool(DISPLAY_SCENE_RE.search(query))


def _has_title_or_allcaps(query: str) -> bool:
    for match in TITLE_OR_ALLCAPS_RE.findall(query):
        token = match.strip()
        if len(token) >= 2 and (token.isupper() or any(ch.isupper() for ch in token[1:])):
            return True
    return False


def _has_object_signal(query: str) -> bool:
    lower = query.lower()
    has_object = any(term in lower for term in OBJECT_MAP)
    has_color = any(re.search(rf"(?<!\w){re.escape(color)}(?!\w)", lower) for color in COLOR_MAP)
    return (has_object and has_color) or any(_iter_count_object_pairs(lower))


def _iter_count_object_pairs(lower_query: str):
    object_alt = "|".join(re.escape(term) for term in sorted(OBJECT_MAP, key=len, reverse=True))
    number_alt = "|".join(re.escape(term) for term in sorted(NUMBER_WORDS, key=len, reverse=True))
    pattern = re.compile(
        rf"\b(\d+|{number_alt})\s+(?:chiếc|con|cái|người)?\s*({object_alt})\b",
        re.I,
    )
    for number_raw, object_text in pattern.findall(lower_query):
        yield (
            int(number_raw) if number_raw.isdigit() else NUMBER_WORDS.get(number_raw, 1),
            object_text,
        )
