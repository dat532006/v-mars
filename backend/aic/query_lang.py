"""Pure query-language routing for CLIP and lexical channels."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

LANGUAGES = ("en", "generic", "vi", "none")


@dataclass(frozen=True)
class QueryTexts:
    """Texts selected for the vector and lexical retrieval channels."""

    vector_text: str
    lexical_text: str
    vector_lang: str
    lexical_lang: str


@dataclass(frozen=True)
class EventTexts:
    """TRAKE event texts selected for CLIP and their source language."""

    vector_texts: tuple[str, ...]
    vector_lang: str


def _text(entry: dict, field: str) -> str:
    return (entry.get(field) or "").strip()


def query_texts(entry: dict) -> QueryTexts:
    """Preserve EN/generic/VI precedence while recording each selected source."""
    en = _text(entry, "query_en")
    vi = _text(entry, "query_vi")
    generic = _text(entry, "query")

    if en:
        vector_text, vector_lang = en, "en"
    elif generic:
        vector_text, vector_lang = generic, "generic"
    elif vi:
        vector_text, vector_lang = vi, "vi"
    else:
        vector_text, vector_lang = "", "none"

    if vi:
        lexical_text, lexical_lang = vi, "vi"
    elif generic:
        lexical_text, lexical_lang = generic, "generic"
    elif en:
        lexical_text, lexical_lang = en, "en"
    else:
        lexical_text, lexical_lang = "", "none"

    return QueryTexts(
        vector_text=vector_text,
        lexical_text=lexical_text,
        vector_lang=vector_lang,
        lexical_lang=lexical_lang,
    )


def event_texts(entry: dict) -> EventTexts:
    """Select TRAKE event strings with EN/generic/VI precedence and provenance."""
    selected: list | tuple = []
    language = "none"
    for field, candidate_language in (
        ("events_en", "en"),
        ("events", "generic"),
        ("events_vi", "vi"),
    ):
        candidate = entry.get(field) or []
        if candidate:
            selected = candidate
            language = candidate_language
            break

    return EventTexts(
        vector_texts=tuple(str(text).strip() for text in selected if str(text).strip()),
        vector_lang=language,
    )


def summarize_query_languages(
    items: Iterable[QueryTexts | EventTexts],
) -> dict[str, int]:
    """Count selected CLIP input sources in stable display order."""
    counts = {language: 0 for language in LANGUAGES}
    for item in items:
        counts[item.vector_lang] += 1
    return counts
