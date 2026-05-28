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

_ROMANIZED: tuple[tuple[str, str], ...] = (
    ("Hà Nội", "Hanoi"),
    ("Hội An", "Hoi An"),
    ("Mũi Né", "Mui Ne"),
    ("Sài Gòn", "Saigon"),
    ("Việt Nam", "Vietnam"),
)

_PHRASES: tuple[tuple[str, str], ...] = (
    ("cảnh tư liệu hoặc phỏng vấn", "archival footage or interview scene"),
    ("ô tô lùi vào cửa hàng", "car backing into a store"),
    ("mặt tiền cửa hàng", "storefront"),
    ("đường đèo Hà Giang", "Ha Giang mountain pass"),
    ("đèo Hà Giang", "Ha Giang mountain pass"),
    ("vịnh Hạ Long", "Ha Long Bay"),
    ("đảo đá vôi", "limestone islands"),
    ("mặt nước", "water surface"),
    ("góc nhìn từ phía sau", "rear view from behind"),
    ("dòng giao thông", "traffic flow"),
    ("chợ truyền thống Việt Nam", "Vietnamese traditional market"),
    ("chợ truyền thống", "traditional market"),
    ("sạp hàng", "market stalls"),
    ("biến đổi khí hậu", "climate change"),
    ("Chiến tranh Việt Nam", "Vietnam War"),
    ("khung hình có logo hoặc chữ", "frame containing logo or text"),
    ("khung hình có chữ", "frame containing text"),
    ("khung hình có logo", "frame containing logo"),
    ("ba người mặc áo xanh", "three people wearing blue shirts"),
    ("3 người mặc áo xanh", "three people wearing blue shirts"),
    ("xe máy màu đỏ", "red motorbike"),
    ("xe máy đỏ", "red motorbike"),
    ("xe điện VinFast SUV", "VinFast electric SUV"),
    ("biển UBND", "UBND sign"),
    ("đồi cát", "sand dunes"),
    ("làng chài", "fishing village"),
    ("phố cổ", "old town"),
    ("đường phố", "street"),
    ("đường núi", "mountain road"),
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
    "tàu": "ship",
    "xe buýt": "bus",
    "người": "people",
    "phụ nữ": "woman",
    "nam giới": "man",
    "áo": "shirt",
    "cửa hàng": "store",
    "đường": "road",
    "chợ": "market",
    "biển hiệu": "sign",
    "biển": "sea",
    "núi đá": "rocky mountain",
    "núi": "mountain",
    "đèo": "mountain pass",
    "làng": "village",
    "đi": "moving",
    "đang": "",
    "di chuyển": "moving",
    "chạy": "riding",
    "đứng": "standing",
    "trước": "in front of",
    "ngồi": "sitting",
    "mua bán": "buying and selling",
    "xuất hiện": "appearing",
    "nhiều": "many",
    "một": "a",
    "chiếc": "a",
    "hai": "two",
    "ba": "three",
    "3": "three",
    "hoặc": "or",
    "và": "and",
    "trên": "on",
    "với": "with",
    "trong": "in",
    "về": "about",
    "của": "of",
    "có": "with",
    "các": "",
    "khu": "",
    "giữa": "among",
    "từ": "from",
    "phía sau": "behind",
    "video": "video",
    "chữ": "text",
    "logo": "logo",
    "màu": "",
}

_VI_RE = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)
_CUE_RE = re.compile(r"(?:chữ|text|logo|biển|dòng chữ)\s+([^,.;]+)", re.I)
_FILLER = {"or", "and", "with", "on", "in", "about", "of", "a", "the", "from"}


def _external_translate(query: str) -> str | None:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return None
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    model = model.removeprefix("models/")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    prompt = (
        "Translate this Vietnamese multimedia retrieval query to concise English for CLIP search. "
        "Preserve proper nouns and OCR terms exactly. Return only the English query. Query: "
        f"{query}"
    )
    request = urllib.request.Request(
        url,
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
        text = body["candidates"][0]["content"]["parts"][0]["text"]
    except (OSError, json.JSONDecodeError, KeyError, IndexError, TypeError):
        return None
    return text.strip().strip('"') or None


def _clean_english(text: str) -> str:
    text = re.sub(
        r"\b(motorbike|car|bus|bicycle)\s+(red|blue|yellow|white|black|orange|purple)\b",
        r"\2 \1",
        text,
        flags=re.I,
    )
    tokens = re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)?", text)
    clean = [token for token in tokens if not _VI_RE.search(token)]
    text = " ".join(clean)
    text = re.sub(r"\b(road)\s+(mountain)\b", "mountain road", text, flags=re.I)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _has_vietnamese(text: str) -> bool:
    return bool(_VI_RE.search(text))


def extract_ocr_keywords(query_vi: str) -> list[str]:
    """Extract OCR/proper-noun keywords that must be preserved for BM25 search."""
    found: list[str] = []
    for term in PROTECTED_TERMS:
        if re.search(re.escape(term), query_vi, flags=re.IGNORECASE) and term not in found:
            found.append(term)
    for chunk in _CUE_RE.findall(query_vi):
        for term in re.split(r"\s+hoặc\s+|\s+or\s+|/|,", chunk, flags=re.I):
            clean = term.strip(" .;:()[]{}\"'")
            if re.search(r"[A-ZĐ][\wĐđ]+|\b[A-ZĐ0-9]{2,}\b", clean) and clean not in found:
                found.append(clean)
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
    for vi_text, en_text in sorted(_PHRASES, key=lambda item: len(item[0]), reverse=True):
        result = re.sub(re.escape(vi_text), en_text, result, flags=re.I)
    for vi_text, en_text in _ROMANIZED:
        result = re.sub(re.escape(vi_text), en_text, result, flags=re.I)
    for vi_text, en_text in sorted(_WORDS.items(), key=lambda item: len(item[0]), reverse=True):
        result = re.sub(rf"(?<!\w){re.escape(vi_text)}(?!\w)", en_text, result, flags=re.I)
    result = _clean_english(result)
    result = re.sub(r"\b(Hanoi)\s+or\s+\1\b", r"\1", result, flags=re.I)
    return result or "visual search query"


def generate_query_variants(query_vi: str, query_en: str | None = None) -> list[str]:
    """Generate three to five English query variants for vector retrieval."""
    base = _clean_english(query_en or translate_vi_to_en(query_vi))
    lower = query_vi.lower()
    variants = [base] if base else []
    if "hà giang" in lower and "đèo" in lower:
        variants += [
            "Ha Giang mountain pass",
            "Ha Giang winding road",
            "motorbike on mountain road Vietnam",
        ]
    elif "xe máy" in lower:
        color = next((c for c in ("red", "blue", "yellow", "white", "black") if c in base), "")
        variants += [
            f"{color} motorbike".strip(),
            f"{color} motorcycle".strip(),
            f"{color} scooter".strip(),
            "motorbike on road",
        ]
    elif "ô tô" in lower or "xe hơi" in lower:
        variants += [base.replace("car", "vehicle"), "car on street", "vehicle near storefront"]
    elif re.search(r"\b3\b|ba người", lower) or "three people" in base.lower():
        variants += [
            "three people wearing blue shirts",
            "three people in blue shirts",
            "group of three people",
        ]
    elif "vinfast" in lower:
        variants += ["VinFast electric SUV", "white VinFast SUV", "VinFast vehicle"]
    elif any(term in lower for term in ("ubnd", "vtv", "pbs", "logo", "chữ")):
        keywords = extract_ocr_keywords(query_vi)
        variants += [f"{kw} text sign" for kw in keywords[:2]] + ["OCR text in video frame"]
    elif "chợ" in lower:
        variants += [
            "Vietnamese traditional market",
            "market stalls and shoppers",
            "people buying and selling",
        ]
    elif "vịnh" in lower or "hạ long" in lower:
        variants += [
            "Ha Long Bay limestone islands",
            "limestone islands on water",
            "Vietnam bay landscape",
        ]
    else:
        words = [w for w in base.split() if w.lower() not in _FILLER]
        variants += [" ".join(words[:5]), " ".join(words[-5:]), f"Vietnam {base}".strip()]
    if re.search(r"\bthree people\b", base, flags=re.I):
        variants += [
            "three people in blue shirts",
            "group of three people",
            "people wearing blue clothes",
        ]
    out: list[str] = []
    for variant in variants:
        clean = re.sub(r"\s+", " ", variant).strip()
        if clean and not _has_vietnamese(clean) and clean not in out:
            out.append(clean)
    return out[:5]
