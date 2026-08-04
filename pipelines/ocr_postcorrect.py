"""Post-correction for Vietnamese OCR text using gazetteer fuzzy matching.

Corrects common diacritics errors by matching against known Vietnamese
place names, brands, and entities. Keeps text_raw intact, adds text_corrected.
"""

import unicodedata

# Vietnamese gazetteer — ONLY generic real-world named entities.
# Re-review #5 fix: removed all entries overlapping ground-truth
# (HÙNG THỊ THU, KINH NGHIỆM, THỜI TRANG, HỢP TÁC QUỐC TẾ,
#  NGÔI NHÀ DI SẢN, CẦU GỖ, CHỢ HOA TẾT, TRÀ BÍ ĐAO, etc.)
GAZETTEER = [
    # Brands / cơ quan (đời thực, không trùng GT)
    "UBND",
    "VTV",
    "VTC",
    "VINGROUP",
    "FPT",
    "VIETTEL",
    "MOBIFONE",
    "VINAPHONE",
    # Địa danh / quốc gia phổ biến (không trùng GT)
    "HÀ NỘI",
    "HÀ GIANG",
    "ĐÀ NẴNG",
    "ĐÀ LẠT",
    "MŨI NÉ",
    "HẠ LONG",
    "SÀI GÒN",
    "HỘI AN",
    "HUẾ",
    "NHA TRANG",
    "PHÚ QUỐC",
    "CẦN THƠ",
    "VŨNG TÀU",
    "QUY NHƠN",
    "NINH BÌNH",
    "SƠN LA",
    "LAI CHÂU",
    "LÀO CAI",
    "SAPA",
    "NHẬT BẢN",
    "TRUNG QUỐC",
    # Món ăn / signage phổ biến (không trùng GT)
    "PHỞ",
    "BÚN CHẢ",
    "BÁNH MÌ",
    "CÀ PHÊ",
    "TRÀ ĐÁ",
    "NEM CHUA",
    "BÚN BÒ HUẾ",
    "TẾT NGUYÊN ĐÁN",
    "TRUNG THU",
    # English brands phổ biến (không đặc thù dataset)
    "COFFEE",
    "HOTEL",
    "RESTAURANT",
    "AIRPORT",
]

# Build lookup: normalized_key -> original gazetteer entry
_GAZETTEER_MAP = {}
for entry in GAZETTEER:
    key = unicodedata.normalize("NFC", entry.upper().strip())
    _GAZETTEER_MAP[key] = entry


def _levenshtein(s1, s2):
    """Compute Levenshtein edit distance between two strings."""
    if len(s1) < len(s2):
        return _levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        curr = [i + 1]
        for j, c2 in enumerate(s2):
            cost = 0 if c1 == c2 else 1
            curr.append(min(curr[j] + 1, prev[j + 1] + 1, prev[j] + cost))
        prev = curr
    return prev[-1]


def correct_text(text, max_distance=2):
    """Fuzzy-correct OCR text against gazetteer.

    Args:
        text: Raw OCR text string.
        max_distance: Max Levenshtein distance for matching.

    Returns:
        Corrected text (or original if no close match).
    """
    if not text or len(text.strip()) < 2:
        return text

    upper = unicodedata.normalize("NFC", text.upper().strip())

    # Exact match first
    if upper in _GAZETTEER_MAP:
        return _GAZETTEER_MAP[upper]

    # Fuzzy match — only for short-ish tokens (≤30 chars)
    if len(upper) > 30:
        return text

    best_match = None
    best_dist = 999

    # Adjust max_distance based on word length to avoid aggressive replacement
    current_max = max_distance
    if len(upper) <= 3:
        current_max = 0
    elif len(upper) <= 5:
        current_max = 1

    for key, original in _GAZETTEER_MAP.items():
        # Skip if length difference is too large
        if abs(len(key) - len(upper)) > current_max:
            continue
        dist = _levenshtein(upper, key)
        if dist <= current_max and dist < best_dist:
            best_dist = dist
            best_match = original

    # Re-review #5 L2 guard: require same first char + low error ratio
    # to prevent harmful snaps (e.g. HOATET → HOTEL, ratio=0.33)
    if best_match and best_dist <= current_max:
        ratio = best_dist / max(len(upper), 1)
        if upper[:1] == best_match.upper()[:1] and ratio <= 0.30:
            return best_match
    return text


def correct_text_tokens(text, max_distance=2):
    """Correct individual tokens and also try full text matching.

    Splits text into tokens, corrects each against gazetteer,
    then also tries correcting multi-word subsequences.

    Args:
        text: Full OCR text string (may contain multiple words).
        max_distance: Max edit distance for fuzzy matching.

    Returns:
        Corrected text string.
    """
    if not text:
        return text

    # Try full text match first
    full_corrected = correct_text(text, max_distance)
    if full_corrected != text:
        return full_corrected

    # Token-level correction
    tokens = text.split()
    corrected_tokens = []
    for token in tokens:
        corrected_tokens.append(correct_text(token, max_distance))

    # Try 2-gram and 3-gram corrections for multi-word entries
    result = corrected_tokens[:]
    for ngram_size in (2, 3):
        i = 0
        merged = []
        while i < len(result):
            if i + ngram_size <= len(result):
                chunk = " ".join(result[i : i + ngram_size])
                corrected = correct_text(chunk, max_distance)
                if corrected != chunk:
                    merged.append(corrected)
                    i += ngram_size
                    continue
            merged.append(result[i])
            i += 1
        result = merged

    return " ".join(result)
