"""Regex fallback rules for W3 QueryPlan parsing."""

from __future__ import annotations

import re
from typing import Any

from backend.utils.translation import extract_ocr_keywords

QUERY_TYPES = {"kis", "qa", "temporal", "visual", "ocr", "asr", "object", "mixed", "unknown"}
ANSWER_MODES = {"frame", "text", "segment"}
COLOR_MAP = {
    "đỏ": "red",
    "do": "red",
    "xanh": "blue",
    "vàng": "yellow",
    "trắng": "white",
    "đen": "black",
    "cam": "orange",
    "tím": "purple",
    "red": "red",
    "blue": "blue",
    "yellow": "yellow",
    "white": "white",
    "black": "black",
}
OBJECT_MAP = {
    "người": "person",
    "person": "person",
    "people": "person",
    "phụ nữ": "woman",
    "woman": "woman",
    "nam giới": "man",
    "man": "man",
    "xe máy": "motorbike",
    "motorbike": "motorbike",
    "motorcycle": "motorbike",
    "ô tô": "car",
    "o to": "car",
    "xe hơi": "car",
    "car": "car",
    "xe": "vehicle",
    "vehicle": "vehicle",
    "xe đạp": "bicycle",
    "bicycle": "bicycle",
    "xe buýt": "bus",
    "bus": "bus",
    "thuyền": "boat",
    "boat": "boat",
    "tàu": "ship",
    "ship": "ship",
    "chó": "dog",
    "dog": "dog",
    "mèo": "cat",
    "cat": "cat",
    "biển hiệu": "sign",
    "biển": "sign",
    "sign": "sign",
    "logo": "logo",
}
NUMBER_WORDS = {
    "một": 1,
    "mot": 1,
    "hai": 2,
    "ba": 3,
    "bốn": 4,
    "bon": 4,
    "năm": 5,
    "nam": 5,
    "sáu": 6,
    "sau": 6,
    "bảy": 7,
    "bay": 7,
    "tám": 8,
    "tam": 8,
    "chín": 9,
    "chin": 9,
    "mười": 10,
    "muoi": 10,
}
OCR_RE = re.compile(r"\b(chữ|biển|text|logo|dòng chữ|signboard|caption)\b", re.I)
ASR_RE = re.compile(
    r"\b(nói|nói về|đề cập|phát biểu|âm thanh|nghe|thuyết minh|voice|audio|speech)\b", re.I
)
TEMPORAL_RE = re.compile(
    r"\b(khi|lúc|thời điểm|sau khi|trước khi|chuỗi|đoạn|timeline|sequence)\b", re.I
)
QA_RE = re.compile(
    r"\b(là gì|bao nhiêu|ở đâu|khi nào|ai|gì|why|what|where|when|who|how many)\b", re.I
)
KIS_RE = re.compile(
    r"\b(tìm|frame nào|khung hình nào|video nào|timestamp|thời gian nào|find)\b", re.I
)
TITLE_OR_ALLCAPS_RE = re.compile(r"\b[A-ZĐ][A-Za-zĐđ0-9]*(?:\s+[A-ZĐ][A-Za-zĐđ0-9]*){0,3}\b")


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
    matched: list[str] = []
    ocr_terms = ocr_keywords if ocr_keywords is not None else extract_ocr_keywords(query)
    checks = [
        ("ocr", OCR_RE.search(query) or ocr_terms or _has_title_or_allcaps(query)),
        ("asr", ASR_RE.search(query)),
        ("object", _has_object_signal(query)),
        ("temporal", TEMPORAL_RE.search(query)),
        ("qa", QA_RE.search(query)),
        ("kis", KIS_RE.search(query)),
    ]
    matched = dedupe([name for name, ok in checks if ok])
    if len(matched) >= 2:
        return "mixed", matched
    if len(matched) == 1:
        return matched[0], matched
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
        "temporal": _boosts(1.0, 1.0, 1.0, 1.0),
        "qa": _boosts(0.5, 1.0, 1.0, 0.5),
        "unknown": _boosts(1.0, 1.0, 1.0, 1.0),
    }
    strategy = dict(strategies.get(query_type, strategies["unknown"]))
    strategy["use_vlm_rerank"] = query_type in {"visual", "object", "mixed", "kis", "temporal"}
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
    return _first_match(
        query,
        [
            ("chợ", "market"),
            ("đường phố", "street"),
            ("đường", "road"),
            ("cửa hàng", "storefront"),
            ("mặt tiền", "storefront"),
            ("vịnh", "bay landscape"),
            ("biển", "sign or seaside"),
            ("núi", "mountain"),
            ("đèo", "mountain pass"),
            ("bản tin", "news broadcast"),
            ("lễ hội", "festival"),
            ("sự kiện", "event"),
        ],
    )


def infer_action(query: str) -> str:
    """Infer a lightweight action label for logs/routing."""
    return _first_match(
        query,
        [
            ("đứng", "standing"),
            ("ngồi", "sitting"),
            ("đi", "walking or moving"),
            ("chạy", "running or riding"),
            ("di chuyển", "moving"),
            ("mua bán", "buying and selling"),
            ("phát biểu", "speaking"),
            ("nói", "speaking"),
            ("tụ tập", "gathering"),
        ],
    )


def _boosts(visual: float, ocr: float, asr: float, obj: float) -> dict[str, float]:
    return {"boost_visual": visual, "boost_ocr": ocr, "boost_asr": asr, "boost_object": obj}


def _first_match(query: str, pairs: list[tuple[str, str]]) -> str:
    lower = query.lower()
    return next((value for term, value in pairs if term in lower), "")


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
        rf"\b(\d+|{number_alt})\s+(?:chiếc|con|cái|người)?\s*({object_alt})\b", re.I
    )
    for number_raw, object_text in pattern.findall(lower_query):
        yield (
            int(number_raw) if number_raw.isdigit() else NUMBER_WORDS.get(number_raw, 1),
            object_text,
        )
