"""CLIP-vs-lexical language routing and provenance (P1-06, NEW-3)."""

from __future__ import annotations

import unittest

from backend.aic.media_info import MediaInfo, MediaInfoStore
from backend.aic.query_lang import (
    event_texts,
    query_texts,
    summarize_query_languages,
)
from backend.aic.retrieval import _tokenize, metadata_boost


class QueryTextsTests(unittest.TestCase):
    def test_bilingual_entry_splits_languages(self) -> None:
        selected = query_texts(
            {
                "query_en": "a man rides a red motorbike",
                "query_vi": "người đàn ông đi xe máy đỏ",
            }
        )
        assert selected.vector_text == "a man rides a red motorbike"
        assert selected.vector_lang == "en"
        assert selected.lexical_text == "người đàn ông đi xe máy đỏ"
        assert selected.lexical_lang == "vi"

    def test_english_only_entry_uses_english_for_both(self) -> None:
        selected = query_texts({"query_en": "red car"})
        assert selected.vector_text == "red car"
        assert selected.lexical_text == "red car"
        assert selected.vector_lang == "en"
        assert selected.lexical_lang == "en"

    def test_generic_query_field_fallback_is_recorded(self) -> None:
        selected = query_texts({"query": "xe đỏ"})
        assert selected.vector_text == "xe đỏ"
        assert selected.lexical_text == "xe đỏ"
        assert selected.vector_lang == "generic"
        assert selected.lexical_lang == "generic"

    def test_vietnamese_only_fallback_is_recorded(self) -> None:
        selected = query_texts({"query_vi": "xe đỏ"})
        assert selected.vector_text == "xe đỏ"
        assert selected.vector_lang == "vi"
        assert selected.lexical_lang == "vi"

    def test_vi_resolver_translates_only_when_no_english(self) -> None:
        selected = query_texts({"query_vi": "xe đỏ"}, vi_resolver=lambda _: "red car")
        assert selected.vector_text == "red car"
        assert selected.vector_lang == "vi2en"
        # lexical channel still uses the raw Vietnamese for VI metadata boost.
        assert selected.lexical_text == "xe đỏ"
        assert selected.lexical_lang == "vi"

    def test_en_field_routes_precomputed_translation_to_vector(self) -> None:
        # H1: a precomputed machine translation in a custom column feeds the
        # vector channel while the original query_vi stays on lexical — the
        # standalone vi2en file dropped query_vi and silently lexed in English.
        selected = query_texts(
            {
                "query_vi": "người đàn ông xe máy đỏ",
                "query_en_vinai": "a man on a red motorbike",
            },
            en_field="query_en_vinai",
        )
        assert selected.vector_text == "a man on a red motorbike"
        assert selected.vector_lang == "en"
        assert selected.lexical_text == "người đàn ông xe máy đỏ"
        assert selected.lexical_lang == "vi"

    def test_en_field_default_is_query_en(self) -> None:
        # A file carrying only the custom field is ignored under the default,
        # so the flag is required — no accidental pickup of query_en_vinai.
        selected = query_texts({"query_en_vinai": "unused", "query_vi": "xe đỏ"})
        assert selected.vector_text == "xe đỏ"
        assert selected.vector_lang == "vi"

    def test_vi_resolver_ignored_when_english_present(self) -> None:
        selected = query_texts(
            {"query_en": "red car", "query_vi": "xe đỏ"},
            vi_resolver=lambda _: "SHOULD NOT BE USED",
        )
        assert selected.vector_text == "red car"
        assert selected.vector_lang == "en"

    def test_vi_resolver_empty_result_falls_back_to_raw_vi(self) -> None:
        selected = query_texts({"query_vi": "xe đỏ"}, vi_resolver=lambda _: "  ")
        assert selected.vector_text == "xe đỏ"
        assert selected.vector_lang == "vi"

    def test_empty_entry_records_none(self) -> None:
        selected = query_texts({})
        assert selected.vector_text == ""
        assert selected.lexical_text == ""
        assert selected.vector_lang == "none"
        assert selected.lexical_lang == "none"

    def test_language_summary_counts_vector_source(self) -> None:
        summary = summarize_query_languages(
            [
                query_texts({"query_en": "one"}),
                query_texts({"query": "two"}),
                query_texts({"query_vi": "ba"}),
                query_texts({}),
            ]
        )
        assert summary == {"en": 1, "generic": 1, "vi": 1, "vi2en": 0, "none": 1}


class EventTextsTests(unittest.TestCase):
    def test_events_preserve_existing_precedence(self) -> None:
        selected = event_texts(
            {
                "events_en": ["first", "second"],
                "events": ["generic"],
                "events_vi": ["đầu tiên"],
            }
        )
        assert selected.vector_texts == ("first", "second")
        assert selected.vector_lang == "en"

    def test_vietnamese_event_fallback_is_recorded(self) -> None:
        selected = event_texts({"events_vi": ["đầu tiên", "tiếp theo"]})
        assert selected.vector_texts == ("đầu tiên", "tiếp theo")
        assert selected.vector_lang == "vi"


class MetadataBoostLanguageTests(unittest.TestCase):
    """The regression NEW-3 measured: EN query vs VI metadata used to score 0."""

    def setUp(self) -> None:
        self.store = MediaInfoStore(
            {
                "V1": MediaInfo(
                    video_id="V1",
                    title="Người đàn ông đi xe máy màu đỏ ban đêm",
                )
            }
        )

    def test_english_query_scores_zero_against_vietnamese_metadata(self) -> None:
        en_tokens = _tokenize("a man rides a red motorbike at night")
        assert metadata_boost(en_tokens, self.store, "V1") == 0.0

    def test_vietnamese_lexical_text_scores_positive(self) -> None:
        selected = query_texts(
            {
                "query_en": "a man rides a red motorbike",
                "query_vi": "người đàn ông xe máy đỏ",
            }
        )
        vi_tokens = _tokenize(selected.lexical_text)
        assert metadata_boost(vi_tokens, self.store, "V1") > 0.0


if __name__ == "__main__":
    unittest.main()
