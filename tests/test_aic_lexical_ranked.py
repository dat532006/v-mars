"""Deterministic ranked BM25 primitive required before T3.2."""

from __future__ import annotations

import pytest

from backend.aic.lexical import (
    OCR_LEXICAL_NORMALIZATION_VERSION,
    BM25Index,
    normalize_ocr_text,
    tokenize,
    tokenize_ocr,
)


def test_ranked_search_has_an_exact_stable_order() -> None:
    index = BM25Index(
        {
            "b": "mazut price",
            "a": "mazut price",
            "strong": "mazut mazut mazut price",
            "weak": "price only",
        }
    )

    hits = index.search(tokenize("mazut price"), top_k=10)

    assert [hit.doc_id for hit in hits] == ["strong", "a", "b", "weak"]
    assert all(0.0 < hit.score <= 1.0 for hit in hits)


def test_ranked_search_is_bounded_and_rejects_an_invalid_limit() -> None:
    index = BM25Index({f"doc-{i}": "same text" for i in range(20)})

    assert len(index.search(["same"], top_k=3)) == 3
    with pytest.raises(ValueError, match="top_k must be positive"):
        index.search(["same"], top_k=0)


def test_empty_oov_and_empty_document_are_not_searchable() -> None:
    index = BM25Index({"empty": "", "match": "visible text"})

    assert index.search([], top_k=10) == []
    assert index.search(["not-in-index"], top_k=10) == []
    assert [hit.doc_id for hit in index.search(["visible"], top_k=10)] == ["match"]


def test_ocr_normalization_is_explicit_accent_folded_and_separate() -> None:
    text = "  GIÁ ĐIỆN  "

    assert OCR_LEXICAL_NORMALIZATION_VERSION == "aic-ocr-lexical-v1"
    assert normalize_ocr_text(text) == "  gia dien  "
    assert tokenize_ocr(text) == ["gia", "dien"]
    assert tokenize(text) == ["giá", "điện"]
