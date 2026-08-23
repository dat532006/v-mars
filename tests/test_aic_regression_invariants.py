from __future__ import annotations

import numpy as np
import pytest

from backend.aic.corpus import (
    PRODUCTION_SHOT_RATIO_MAX,
    PRODUCTION_SHOT_RATIO_MIN,
    SHOT_COS_BY_EMBED_SPACE,
    production_shot_ratio,
)
from backend.aic.service import (
    DEFAULT_ARMS,
    PRODUCTION_CORPUS_EMBED_SPACES,
    encode_chunked_query,
    long_query_warning,
)


class _TokenEncoder:
    max_content_tokens = 3

    def __init__(self) -> None:
        self.encoded_one: list[str] = []
        self.encoded_batches: list[list[str]] = []

    @staticmethod
    def count_tokens(text: str) -> int:
        return len(text.split())

    def encode_one(self, text: str) -> np.ndarray:
        self.encoded_one.append(text)
        return np.array([1.0, 0.0], dtype=np.float32)

    def encode(self, texts: list[str]) -> np.ndarray:
        self.encoded_batches.append(list(texts))
        return np.array([[1.0, 0.0] for _text in texts], dtype=np.float32)


def test_no_silent_truncation() -> None:
    """Production defaults are deliberate: off warns, mean preserves every word."""
    assert [arm.query_chunking for arm in DEFAULT_ARMS] == ["off", "off", "mean"]
    query = "one two three four five six seven eight nine"

    for arm in DEFAULT_ARMS:
        encoder = _TokenEncoder()
        warning = long_query_warning(arm.name, query, encoder)
        assert warning is not None and "truncates overflow silently" in warning
        encode_chunked_query(encoder, query, mode=arm.query_chunking)
        if arm.query_chunking == "off":
            assert encoder.encoded_one == [query]
            assert not encoder.encoded_batches
        else:
            chunks = encoder.encoded_batches[0]
            assert " ".join(chunks).split() == query.split()
            assert all(
                encoder.count_tokens(chunk) <= encoder.max_content_tokens for chunk in chunks
            )


def test_shot_granularity() -> None:
    """Every configured production corpus has calibrated, non-parity truth."""
    configured = {arm.corpus_dir for arm in DEFAULT_ARMS}
    assert configured == set(PRODUCTION_CORPUS_EMBED_SPACES)
    assert all("parity" not in path.casefold() for path in configured)
    assert set(PRODUCTION_CORPUS_EMBED_SPACES.values()) <= set(SHOT_COS_BY_EMBED_SPACE)
    for embed_space in PRODUCTION_CORPUS_EMBED_SPACES.values():
        assert 0.0 < SHOT_COS_BY_EMBED_SPACE[embed_space] < 1.0

    assert production_shot_ratio(10, 4) == PRODUCTION_SHOT_RATIO_MIN
    assert production_shot_ratio(10, 5) == PRODUCTION_SHOT_RATIO_MAX
    with pytest.raises(ValueError, match="outside production range"):
        production_shot_ratio(10, 3)
