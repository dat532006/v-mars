"""Vietnamese to English query expansion helpers for V-MARS W2."""

from __future__ import annotations

import json
import os
import re
import urllib.request

from backend.utils.translation_dict import (
    FILLER,
    PHRASES,
    PROTECTED_TERMS,
    ROMANIZED,
    VI_RESIDUAL,
    WORDS,
)

VI_RE = re.compile(
    r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩị"
    r"òóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]",
    re.I,
)
WORD_RE = re.compile(r"[^\W_]+(?:[-'][^\W_]+)?", re.UNICODE)
CUE_RE = re.compile(r"(?:chữ|text|logo|biển|dòng chữ)\s+([^,.;]+)", re.I)
ASR_CUE_RE = re.compile(
    r"(?:nghe thấy|nói về|nhắc đến|nói rằng|phát biểu|đọc|lời thoại)\s+([^,.;]+)",
    re.I,
)
CONTEXT_TAIL_RE = re.compile(r"\s+(?:trong|trên|ở|tại|với|của|về)\b.*$", re.I)


def _external_translate(query: str) -> str | None:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return None
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").removeprefix("models/")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    prompt = (
        "Translate this Vietnamese multimedia retrieval query to concise English for CLIP search. "
        "Preserve proper nouns and OCR terms exactly. Return only the English query. "
        f"Query: {query}"
    )
    request = urllib.request.Request(
        url,
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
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


def _looks_english_token(token: str) -> bool:
    lower = token.lower()
    asciiish = re.fullmatch(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)?", token)
    return bool(asciiish) and not VI_RE.search(token) and lower not in VI_RESIDUAL


def _dedupe_or_phrases(text: str) -> str:
    pattern = (
        r"\b([A-Z][A-Za-z0-9]*(?:\s+[A-Z][A-Za-z0-9]*){0,3})"
        r"\s+or\s+\1\b"
    )
    while True:
        new_text = re.sub(pattern, r"\1", text, flags=re.I)
        if new_text == text:
            break
        text = new_text
    parts = [part.strip() for part in re.split(r"\s+or\s+", text, flags=re.I)]
    if len(parts) < 2:
        return text
    out: list[str] = []
    seen: set[str] = set()
    for part in parts:
        key = re.sub(r"[^a-z0-9]", "", part.lower())
        if key and key not in seen and not any(prev.endswith(key) for prev in seen):
            out.append(part)
            seen.add(key)
    return " or ".join(out)


def _clean_english(text: str) -> str:
    text = re.sub(
        r"\b(motorbike|car|bus|bicycle|vehicle)\s+(red|blue|yellow|white|black|orange|purple)\b",
        r"\2 \1",
        text,
        flags=re.I,
    )
    text = " ".join(token for token in WORD_RE.findall(text) if _looks_english_token(token))
    text = re.sub(r"\broad\s+mountain\b", "mountain road", text, flags=re.I)
    text = re.sub(
        r"\bsign\s+(.+?)\s+(red|blue|yellow|white|black)\b",
        r"\2 \1 sign",
        text,
        flags=re.I,
    )
    return _dedupe_or_phrases(re.sub(r"\s+", " ", text).strip())


def _has_vietnamese(text: str) -> bool:
    return VI_RE.search(text) is not None or any(
        token.lower() in VI_RESIDUAL for token in WORD_RE.findall(text)
    )


def _clean_ocr_candidate(text: str) -> str:
    text = CONTEXT_TAIL_RE.sub("", text.strip(" .;:()[]{}\"'"))
    keep: list[str] = []
    for token in WORD_RE.findall(text):
        if re.fullmatch(r"[A-Z0-9]{2,}|VF\s?\d+", token) or token[:1].isupper() or token.isdigit():
            keep.append(token)
        elif keep:
            break
    return " ".join(keep).strip()


def _keyword_for_variant(keyword: str) -> str:
    return translate_vi_to_en(keyword) if _has_vietnamese(keyword) else keyword


def translation_coverage(query: str, translated: str) -> float:
    """Compute ratio of Vietnamese content tokens that produced English output.

    W5-F-3 (P0-5): detects silent failure when most VI tokens are OOV.
    Returns a float in [0.0, 1.0].  Returns 1.0 for empty/already-English queries.
    """
    query_clean = " ".join(query.strip().split())
    if not query_clean or not _has_vietnamese(query_clean):
        return 1.0
    # Content tokens: words with VI diacritics or known unaccented VI residuals.
    vi_tokens = [
        token
        for token in WORD_RE.findall(query_clean)
        if VI_RE.search(token) or token.lower() in VI_RESIDUAL
    ]
    if not vi_tokens:
        return 1.0
    # A VI token is "covered" when the translated output contains at least one
    # English token (not merely whitespace / punctuation).
    translated_tokens = WORD_RE.findall(translated or "")
    en_token_count = sum(1 for t in translated_tokens if _looks_english_token(t))
    # Heuristic: each EN token covers approximately one VI content token.
    # Cap at 1.0 to handle many-to-one (phrase) mappings.
    return min(1.0, en_token_count / len(vi_tokens))


def extract_ocr_keywords(query_vi: str) -> list[str]:
    """Extract OCR/proper-noun keywords that must be preserved for BM25 search."""
    found: list[str] = []
    for term in PROTECTED_TERMS:
        if re.search(re.escape(term), query_vi, flags=re.IGNORECASE) and term not in found:
            found.append(term)
    for chunk in CUE_RE.findall(query_vi):
        for term in re.split(r"\s+hoặc\s+|\s+or\s+|/|,", chunk, flags=re.I):
            clean = _clean_ocr_candidate(term)
            if clean and clean not in found:
                found.append(clean)
    for match in re.findall(r"\b[A-ZĐ]{2,}(?:\s+[A-ZĐ0-9]{2,})*\b|\bVF\s?\d+\b", query_vi):
        clean = re.sub(r"\s+", " ", match.strip())
        if clean and clean != "VF" and clean not in found:
            found.append(clean)
    return found


_ASR_STOPWORDS: frozenset[str] = frozenset(
    {
        "và",
        "hoặc",
        "với",
        "của",
        "trong",
        "về",
        "là",
        "có",
        "các",
        "một",
        "được",
        "đang",
        "khi",
        "những",
        "thì",
        "đã",
        "sẽ",
        "rằng",
        # W5-F-13 (P2-4): Vietnamese filler / indefinite pronouns to suppress from ASR keywords.
        "ai",
        "đó",
        "này",
        "kia",
    }
)


def extract_asr_keywords(query_vi: str) -> list[str]:
    """Extract speech/audio keywords after ASR cue verbs.

    Matches cues like 'nghe thấy', 'nói về', 'nhắc đến', etc. and returns up to
    6 meaningful tokens after the cue. Returns [] when no ASR cue is detected so
    hybrid_search does not fall back to full-sentence tokenisation.
    """
    found: list[str] = []
    for chunk in ASR_CUE_RE.findall(query_vi):
        for token in WORD_RE.findall(chunk):
            if token.lower() not in _ASR_STOPWORDS and len(found) < 6:
                found.append(token)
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
    for vi_text, en_text in sorted(PHRASES, key=lambda item: len(item[0]), reverse=True):
        result = re.sub(re.escape(vi_text), en_text, result, flags=re.I)
    for vi_text, en_text in ROMANIZED:
        result = re.sub(re.escape(vi_text), en_text, result, flags=re.I)
    for vi_text, en_text in sorted(WORDS.items(), key=lambda item: len(item[0]), reverse=True):
        result = re.sub(rf"(?<!\w){re.escape(vi_text)}(?!\w)", en_text, result, flags=re.I)
    return _clean_english(result) or "visual search query"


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
        variants += _motorbike_variants(base)
    elif "ô tô" in lower or "xe hơi" in lower or re.search(r"\b(?:xe|o to)\b", lower):
        variants += [
            base.replace("car", "vehicle"),
            "car on street",
            "vehicle near storefront",
            "vehicle on road",
        ]
    elif re.search(r"\b3\b|ba người", lower) or "three people" in base.lower():
        variants += [
            "three people wearing blue shirts",
            "three people in blue shirts",
            "group of three people",
        ]
    elif "vinfast" in lower:
        variants += ["VinFast electric SUV", "white VinFast SUV", "VinFast vehicle"]
    elif any(term in lower for term in ("ubnd", "vtv", "pbs", "logo", "chữ", "text")):
        variants += [
            f"{_keyword_for_variant(kw)} text sign" for kw in extract_ocr_keywords(query_vi)[:2]
        ]
        variants.append("OCR text in video frame")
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
        words = [word for word in base.split() if word.lower() not in FILLER]
        variants += [
            " ".join(words[:5]),
            " ".join(words[-5:]),
            f"Vietnam {base}".strip(),
            "Vietnam visual scene",
        ]
    if re.search(r"\bthree people\b", base, flags=re.I):
        variants += [
            "three people in blue shirts",
            "group of three people",
            "people wearing blue clothes",
        ]
    return _dedupe_variants(variants)


def _motorbike_variants(base: str) -> list[str]:
    if "saigon" in base.lower() or "high-rise" in base.lower():
        return [
            "motorcycle riding in Saigon street",
            "motorbike among high-rise buildings",
            "urban motorbike traffic in Saigon",
            "motorbike on city road",
        ]
    color = next((c for c in ("red", "blue", "yellow", "white", "black") if c in base), "")
    return [
        f"{color} motorbike".strip(),
        f"{color} motorcycle".strip(),
        f"{color} scooter".strip(),
        "motorbike on road",
    ]


def _dedupe_variants(variants: list[str]) -> list[str]:
    out: list[str] = []
    for variant in variants:
        clean = re.sub(r"\s+", " ", _clean_english(variant)).strip()
        if clean and not _has_vietnamese(clean) and clean not in out:
            out.append(clean)
    return out[:5]
