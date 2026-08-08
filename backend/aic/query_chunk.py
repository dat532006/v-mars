"""Split a too-long query into token-budget-respecting chunks.

CLIP tokenizes to a 77-token context, SigLIP 2 to 64, and both **silently
truncate** the overflow (see ``backend.aic.encoder`` and the
``LONG_QUERY_WORD_WARN`` heuristic in ``scripts/aic_search.py``). Measured on
the 100 BTC KIS queries with the real ``ViT-B-32-quickgelu`` tokenizer:
median 88 content tokens, max 148 — **80/100 queries exceed CLIP's 77-token
context**, and for the ones that do, the median dropped fraction is 20% (max
49%). The dropped tail is usually the most distinguishing detail in an AIC
description ("top-right corner has the HTV9 logo and the 06:41 clock").

This module has no opinion on *how* a chunked query gets used downstream
(mean-pool the vectors, max-pool the per-row scores, ...) — that policy lives
in the encoder/retrieval layer (``encode_pooled`` / ``--query-chunking``). It
only answers "how do I cut this text into pieces that each fit," which is a
pure string problem and is tested as one: no torch, no tokenizer model, just
an injected ``count_tokens`` callable.
"""

from __future__ import annotations

import re
from typing import Callable

CountTokens = Callable[[str], int]

# Sentence boundary: a .?! followed by whitespace. Vietnamese uses the same
# terminal punctuation as English, so no locale-specific rule is needed here
# (contrast backend.aic.lexical.tokenize, which does need one, for word
# length). This is intentionally simple — it does not try to avoid splitting
# on abbreviations/decimals; an occasional over-split just yields one extra,
# still-valid chunk, which is a fine trade for staying dependency-free.
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")
# Clause boundary, used only when a single sentence alone exceeds the budget.
_CLAUSE_BOUNDARY = re.compile(r"(?<=[,;:])\s+")


def split_for_context(text: str, max_tokens: int, count_tokens: CountTokens) -> list[str]:
    """Split ``text`` into chunks each within ``max_tokens`` per ``count_tokens``.

    Greedy sentence-level packing: sentences are appended to the current chunk
    while it stays within budget; a new chunk starts once the next sentence
    would push it over. A single sentence that alone exceeds ``max_tokens`` is
    recursively split on clause punctuation (comma/semicolon/colon), then on
    whitespace as a last resort — so this always terminates and never drops a
    word, even for a run-on query with no sentence punctuation at all.

    A query that already fits is returned unchanged as a single-element list
    (blank input included), so callers can call this unconditionally without
    special-casing the common case — most AIC queries fit in one chunk.
    """
    text = text.strip()
    if not text or count_tokens(text) <= max_tokens:
        return [text]
    return _pack(_SENTENCE_BOUNDARY.split(text), max_tokens, count_tokens, _split_clause)


def _split_clause(unit: str, max_tokens: int, count_tokens: CountTokens) -> list[str]:
    parts = _CLAUSE_BOUNDARY.split(unit)
    if len(parts) > 1:
        return _pack(parts, max_tokens, count_tokens, _split_words)
    return _split_words(unit, max_tokens, count_tokens)


def _split_words(unit: str, max_tokens: int, count_tokens: CountTokens) -> list[str]:
    words = unit.split()
    if len(words) <= 1:
        # A single unsplittable token over budget: nothing more to cut without
        # mutilating it. Let it through as-is; the encoder will truncate it,
        # same as today, but this is now a one-token edge case, not the norm.
        return [unit] if unit else []
    chunks: list[str] = []
    current: list[str] = []
    for word in words:
        candidate = " ".join([*current, word])
        if current and count_tokens(candidate) > max_tokens:
            chunks.append(" ".join(current))
            current = [word]
        else:
            current.append(word)
    if current:
        chunks.append(" ".join(current))
    return chunks


def _pack(
    units: list[str],
    max_tokens: int,
    count_tokens: CountTokens,
    split_oversized: Callable[[str, int, CountTokens], list[str]],
) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    for raw in units:
        unit = raw.strip()
        if not unit:
            continue
        if count_tokens(unit) > max_tokens:
            if current:
                chunks.append(" ".join(current))
                current = []
            chunks.extend(split_oversized(unit, max_tokens, count_tokens))
            continue
        candidate = " ".join([*current, unit])
        if current and count_tokens(candidate) > max_tokens:
            chunks.append(" ".join(current))
            current = [unit]
        else:
            current.append(unit)
    if current:
        chunks.append(" ".join(current))
    return chunks
