"""Shared helpers for lightweight retrieval channels."""

from __future__ import annotations

from typing import Any

from backend.utils.text_normalization import normalized_variants, strip_accents, tokenize_query


def quoted_fts_phrase(text: str) -> str:
    escaped = text.replace('"', '""')
    return f'"{escaped}"'


def build_fts_query(keywords: list[str]) -> tuple[str, list[str]]:
    phrases: list[str] = []
    matched_terms: list[str] = []
    for keyword in keywords:
        for variant in normalized_variants(keyword):
            if len(variant) < 2:
                continue
            if variant not in matched_terms:
                matched_terms.append(variant)
            phrase = quoted_fts_phrase(variant)
            if phrase not in phrases:
                phrases.append(phrase)
            for token in tokenize_query(variant):
                token_phrase = quoted_fts_phrase(token)
                if token_phrase not in phrases:
                    phrases.append(token_phrase)
    if not phrases:
        return "", []
    return " OR ".join(phrases[:32]), matched_terms


def score_from_bm25(value: Any, rank: int) -> float:
    try:
        raw = abs(float(value))
    except (TypeError, ValueError):
        raw = float(rank)
    return 1.0 / (1.0 + raw + rank * 0.001)


def matched_terms(text: str, terms: list[str]) -> list[str]:
    text_norm = strip_accents(text)
    matches = []
    for term in terms:
        if strip_accents(term) in text_norm and term not in matches:
            matches.append(term)
    return matches


def video_filter_sql(video_ids: list[str] | None, alias: str = "fr") -> tuple[str, list[str]]:
    if not video_ids:
        return "", []
    placeholders = ",".join("?" for _ in video_ids)
    return f" AND {alias}.video_id IN ({placeholders})", list(video_ids)
