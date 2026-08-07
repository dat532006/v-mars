"""Pure query-language routing for CLIP and lexical channels."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable

# "vi2en": a Vietnamese source translated into English by a resolver (Track B).
LANGUAGES = ("en", "generic", "vi", "vi2en", "none")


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


def query_texts(
    entry: dict,
    vi_resolver: Callable[[str], str] | None = None,
    en_field: str = "query_en",
) -> QueryTexts:
    """Preserve EN/generic/VI precedence while recording each selected source.

    ``vi_resolver`` (Track B) is an optional Vietnamese→English translator. It is
    applied **only** when the vector channel would otherwise be raw Vietnamese
    (no ``query_en``/``query`` given): the returned ``vector_text`` becomes the
    English translation and ``vector_lang`` becomes ``"vi2en"``. Without a
    resolver the raw Vietnamese is returned with ``vector_lang=="vi"`` — the
    caller must then use a Vietnamese-capable encoder (Track A/C); scripts that
    pair it with an English-only tower raise (see scripts/aic_search.py).

    ``en_field`` names the entry field feeding the English/vector channel
    (default ``"query_en"``). Point it at a *precomputed* machine-translation
    column (e.g. ``"query_en_vinai"``) to run Track B from a file — no NMT is
    loaded at search time — while the original ``query_vi`` stays on the lexical
    channel so the metadata boost still matches BTC's Vietnamese metadata. This
    is what the standalone vi2en file could not do: it dropped ``query_vi``, so
    its lexical channel silently ran on English (P1-06/NEW-3).
    """
    en = _text(entry, en_field)
    vi = _text(entry, "query_vi")
    generic = _text(entry, "query")

    if en:
        vector_text, vector_lang = en, "en"
    elif generic:
        vector_text, vector_lang = generic, "generic"
    elif vi and vi_resolver is not None:
        translated = (vi_resolver(vi) or "").strip()
        vector_text, vector_lang = (translated, "vi2en") if translated else (vi, "vi")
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
