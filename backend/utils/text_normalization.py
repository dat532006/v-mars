"""Text normalization helpers shared by OCR, translation, and retrieval."""

from __future__ import annotations

import re
import unicodedata

_WHITESPACE_RE = re.compile(r"\s+")
_TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)
_QUERY_ALIASES = {
    "ubnd": ["uy ban"],
    "uy ban": ["ubnd"],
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
