"""CLIP-vs-lexical language split (P1-06, NEW-3).

The vector channel wants English (OpenAI CLIP is English-biased); the lexical
metadata boost wants Vietnamese (BTC metadata is Vietnamese). Feeding one
language to both — as the naive P1-06 fix would — zeroes out whichever channel
gets the wrong language. These assert the two are routed independently.
"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

from backend.aic.media_info import MediaInfo, MediaInfoStore
from backend.aic.retrieval import _tokenize, metadata_boost

# aic_search lives in scripts/ and is not a package module; load it by path.
_SEARCH_PATH = Path(__file__).resolve().parent.parent / "scripts" / "aic_search.py"
_spec = importlib.util.spec_from_file_location("aic_search_mod", _SEARCH_PATH)
assert _spec and _spec.loader
aic_search = importlib.util.module_from_spec(_spec)
sys.modules["aic_search_mod"] = aic_search
_spec.loader.exec_module(aic_search)


class QueryTextsTests(unittest.TestCase):
    def test_bilingual_entry_splits_languages(self) -> None:
        vector, lexical = aic_search._query_texts(
            {"query_en": "a man rides a red motorbike", "query_vi": "người đàn ông đi xe máy đỏ"}
        )
        assert vector == "a man rides a red motorbike"
        assert lexical == "người đàn ông đi xe máy đỏ"

    def test_english_only_entry_uses_english_for_both(self) -> None:
        vector, lexical = aic_search._query_texts({"query_en": "red car"})
        assert vector == "red car"
        assert lexical == "red car"

    def test_generic_query_field_fallback(self) -> None:
        vector, lexical = aic_search._query_texts({"query": "xe đỏ"})
        assert vector == "xe đỏ"
        assert lexical == "xe đỏ"


class MetadataBoostLanguageTests(unittest.TestCase):
    """The regression NEW-3 measured: EN query vs VI metadata used to score 0."""

    def setUp(self) -> None:
        self.store = MediaInfoStore(
            {"V1": MediaInfo(video_id="V1", title="Người đàn ông đi xe máy màu đỏ ban đêm")}
        )

    def test_english_query_scores_zero_against_vietnamese_metadata(self) -> None:
        en_tokens = _tokenize("a man rides a red motorbike at night")
        assert metadata_boost(en_tokens, self.store, "V1") == 0.0

    def test_vietnamese_lexical_text_scores_positive(self) -> None:
        _, lexical = aic_search._query_texts(
            {"query_en": "a man rides a red motorbike", "query_vi": "người đàn ông xe máy đỏ"}
        )
        vi_tokens = _tokenize(lexical)
        assert metadata_boost(vi_tokens, self.store, "V1") > 0.0


if __name__ == "__main__":
    unittest.main()
