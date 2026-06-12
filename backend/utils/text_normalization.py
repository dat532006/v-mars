"""Text normalization helpers shared by OCR, translation, and retrieval."""

from __future__ import annotations

import re
import unicodedata

_WHITESPACE_RE = re.compile(r"\s+")
_TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)
# Tier-B brand / retrieval synonym list.
# Applied at query-expansion time (normalized_variants) so OCR eval data stays clean.
# Keys and values must be lowercase.  Only generic, real-world named entities —
# no dataset-specific strings (see docs/ContractForAI/MultimediaEngineer/phase1/W2/
# w2_ocr_rereview5_gazetteer_leakage_contract.md §L1 for rationale).
_QUERY_ALIASES: dict[str, list[str]] = {
    # Government / organizations
    "ubnd": ["uy ban", "uy ban nhan dan"],
    "uy ban": ["ubnd"],
    "uy ban nhan dan": ["ubnd"],
    # Media brands
    "vtv": ["vtv world", "dai truyen hinh viet nam"],
    "vtv world": ["vtv"],
    "vtc": ["vtc news"],
    # Automotive / tech brands
    "vinfast": ["vf 9", "vf9"],
    "vf 9": ["vinfast"],
    "vf9": ["vinfast"],
    "vingroup": ["vinfast", "vinhomes", "vincom"],
    "viettel": ["viettel telecom"],
    "fpt": ["fpt telecom"],
    "mobifone": ["mobi fone", "mobiphone"],
    "vinaphone": ["vina phone"],
    # Common OCR mis-readings → correct brand (retrieval recall boost)
    "vimfast": ["vinfast"],
    "vihfast": ["vinfast"],
    "vinfsst": ["vinfast"],
    "vinfas": ["vinfast"],
    # Countries commonly in Vietnamese video
    "han quoc": ["korea", "hàn quốc"],
    "korea": ["han quoc", "hàn quốc"],
    "nhat ban": ["japan", "nhật bản"],
    "japan": ["nhat ban", "nhật bản"],
    "trung quoc": ["china", "trung quốc"],
    "china": ["trung quoc", "trung quốc"],
}


def normalize_text(text: str | None) -> str:
    """Normalize Unicode, lowercase, and collapse whitespace."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFC", str(text))
    normalized = normalized.lower().strip()
    return _WHITESPACE_RE.sub(" ", normalized)


def strip_accents(text: str | None) -> str:
    """Return a lowercase accent-free variant suitable for unaccent lookup."""
    normalized = normalize_text(text)
    decomposed = unicodedata.normalize("NFD", normalized)
    stripped = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
    stripped = stripped.replace("\u0111", "d").replace("\u0110", "d")
    return _WHITESPACE_RE.sub(" ", unicodedata.normalize("NFC", stripped)).strip()


def normalize_vietnamese(text: str | None) -> tuple[str, str]:
    """Return normalized and unaccented Vietnamese text variants."""
    normalized = normalize_text(text)
    return normalized, strip_accents(normalized)


def tokenize_query(text: str | None, *, min_len: int = 2) -> list[str]:
    """Tokenize a query into normalized alphanumeric terms."""
    normalized = normalize_text(text)
    tokens = [match.group(0) for match in _TOKEN_RE.finditer(normalized)]
    return [token for token in tokens if len(token) >= min_len]


def normalized_variants(text: str | None) -> list[str]:
    """Return normalized, unaccented, and simple alias variants without duplicates."""
    variants = []
    for variant in (normalize_text(text), strip_accents(text)):
        if variant and variant not in variants:
            variants.append(variant)
    for variant in list(variants):
        for alias in _QUERY_ALIASES.get(strip_accents(variant), []):
            for alias_variant in (normalize_text(alias), strip_accents(alias)):
                if alias_variant and alias_variant not in variants:
                    variants.append(alias_variant)
    return variants
