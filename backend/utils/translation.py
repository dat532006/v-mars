"""Vietnamese to English query expansion helpers for V-MARS W2.

This module is a lightweight W2 prototype. It preserves OCR/proper-noun
keywords for BM25 and produces English text for OpenCLIP vector search.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request

PROTECTED_TERMS: tuple[str, ...] = (
    "UBND",
    "VTV",
    "VTV4",
    "VNA",
    "VinFast",
    "VF9",
    "VF8",
    "VF 9",
    "VF 8",
    "Hà Nội",
    "Hội An",
    "Mũi Né",
    "Ha Giang",
    "Sài Gòn",
    "Saigon",
    "PBS",
    "Agent Orange",
    "The Vietnam War",
)

_PHRASES: tuple[tuple[str, str], ...] = (
    ("ba người mặc áo xanh", "three people wearing blue shirts"),
    ("3 người mặc áo xanh", "three people wearing blue shirts"),
    ("đường đèo Hà Giang", "Ha Giang mountain pass"),
    ("đèo Hà Giang", "Ha Giang mountain pass"),
    ("xe máy đỏ", "red motorbike"),
    ("xe điện VinFast SUV", "VinFast electric SUV"),
    ("biển UBND", "UBND sign"),
    ("khung hình có logo hoặc chữ", "frame containing logo or text"),
    ("khung hình có chữ", "frame containing text"),
    ("biến đổi khí hậu", "climate change"),
    ("Chiến tranh Việt Nam", "Vietnam War"),
    ("chợ truyền thống Việt Nam", "Vietnamese traditional market"),
    ("chợ truyền thống", "traditional market"),
    ("đồi cát", "sand dunes"),
    ("làng chài", "fishing village"),
    ("vịnh Hạ Long", "Ha Long Bay"),
    ("đảo đá vôi", "limestone islands"),
    ("phố cổ", "old town"),
    ("đường phố", "street"),
    ("mặt tiền cửa hàng", "storefront"),
)

_WORDS: dict[str, str] = {
    "đỏ": "red",
    "xanh": "blue",
    "vàng": "yellow",
    "trắng": "white",
    "đen": "black",
    "cam": "orange",
    "tím": "purple",
    "xe máy": "motorbike",
    "ô tô": "car",
    "xe hơi": "car",
    "xe đạp": "bicycle",
    "thuyền": "boat",
    "tàu": "vessel",
    "xe buýt": "bus",
    "người": "people",
    "phụ nữ": "woman",
    "nam giới": "man",
    "áo": "shirt",
    "đường": "road",
    "đường phố": "street",
    "chợ": "market",
    "biển": "sea",
    "biển hiệu": "sign",
    "núi": "mountain",
    "đèo": "mountain pass",
    "làng": "village",
    "đi": "moving",
    "chạy": "riding",
    "đứng": "standing",
    "trước": "in front of",
    "màu": "",
    "ngồi": "sitting",
    "mua bán": "buying and selling",
    "xuất hiện": "appearing",
    "nhiều": "many",
    "một": "one",
    "hai": "two",
    "ba": "three",
    "3": "three",
}


def _external_translate(query: str) -> str | None:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return None
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-1.5-flash:generateContent?key={api_key}"
    )
    prompt = (
        "Translate this Vietnamese multimedia retrieval query to concise English "
        "for CLIP search. Preserve proper nouns and OCR terms exactly. "
        f"Query: {query}"
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    try:
        text = body["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        return None
    return text.strip().strip('"') or None


def extract_ocr_keywords(query_vi: str) -> list[str]:
    """Extract OCR/proper-noun keywords that must be preserved for BM25 search."""
    found: list[str] = []
    for term in PROTECTED_TERMS:
        if re.search(re.escape(term), query_vi, flags=re.IGNORECASE) and term not in found:
            found.append(term)
    for match in re.findall(r"\b[A-ZĐ]{2,}(?:\s+[A-ZĐ0-9]{2,})*\b|\bVF\s?\d+\b", query_vi):
        clean = re.sub(r"\s+", " ", match.strip())
        if clean and clean != "VF" and clean not in found:
            found.append(clean)
    return found


def translate_vi_to_en(query: str) -> str:
    """Translate a Vietnamese query to English using API when enabled or offline fallback."""
    query_clean = " ".join(query.strip().split())
    if not query_clean:
        return ""
    if os.getenv("ENABLE_EXTERNAL_API", "false").lower() == "true":
        translated = _external_translate(query_clean)
        if translated:
            return translated

    result = query_clean
    for vi_phrase, en_phrase in sorted(_PHRASES, key=lambda item: len(item[0]), reverse=True):
        result = re.sub(re.escape(vi_phrase), en_phrase, result, flags=re.IGNORECASE)
    for vi_word, en_word in sorted(_WORDS.items(), key=lambda item: len(item[0]), reverse=True):
        result = re.sub(rf"(?<!\w){re.escape(vi_word)}(?!\w)", en_word, result, flags=re.IGNORECASE)
    result = result.replace("Sài Gòn", "Saigon").replace("Hà Nội", "Hanoi")
    result = result.replace("Hội An", "Hoi An").replace("Mũi Né", "Mui Ne")
    result = re.sub(r"\s+", " ", result).strip(" ,")
    return result or query_clean


def generate_query_variants(query_vi: str, query_en: str | None = None) -> list[str]:
    """Generate three to five English query variants for vector retrieval."""
    base = query_en or translate_vi_to_en(query_vi)
    variants: list[str] = []
    lower_vi = query_vi.lower()

    if "xe máy đỏ" in lower_vi:
        variants = ["red motorbike", "red motorcycle", "red scooter"]
    elif "hà giang" in lower_vi and "đèo" in lower_vi:
        variants = [
            "Ha Giang mountain pass",
            "Ha Giang winding road",
            "motorbike on mountain road Vietnam",
        ]
    elif "ubnd" in lower_vi:
        variants = ["UBND sign", "Vietnamese government sign", "person near UBND sign"]
    elif "vinfast" in lower_vi:
        variants = ["VinFast electric SUV", "VinFast vehicle", "white VinFast SUV"]
    elif "vtv" in lower_vi:
        variants = ["VTV news frame", "VTV logo text", "Vietnam television news"]
    elif re.search(r"\b3\b|ba người", lower_vi):
        variants = ["three people wearing blue shirts", "three people in blue clothes"]
    elif "chợ" in lower_vi:
        variants = [base, "Vietnamese traditional market", "market stalls and shoppers"]
    elif "mũi né" in lower_vi:
        variants = [base, "Mui Ne sand dunes", "Mui Ne fishing village"]
    else:
        variants = [base]

    for extra in (base,):
        if extra and extra not in variants:
            variants.append(extra)
    return variants[:5]
