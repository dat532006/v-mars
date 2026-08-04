"""BM25 metadata scoring and the Vietnamese-safe tokenizer."""

from __future__ import annotations

import pytest

from backend.aic.lexical import BM25Index, tokenize
from backend.aic.media_info import MediaInfo, MediaInfoStore
from backend.aic.retrieval import metadata_boost


def _store(**titles: str) -> MediaInfoStore:
    return MediaInfoStore(
        {vid: MediaInfo(video_id=vid, title=text) for vid, text in titles.items()}
    )


class TestTokenize:
    def test_keeps_short_vietnamese_tokens(self):
        # The old `len(t) > 2` filter dropped exactly these, which are the
        # content-bearing words of the query, not stopwords.
        assert tokenize("xe máy màu đỏ") == ["xe", "máy", "màu", "đỏ"]
        assert tokenize("gà nướng") == ["gà", "nướng"]

    def test_lowercases_and_splits_on_punctuation(self):
        assert tokenize("Gà Nướng, Cỏ Xạ Hương!") == ["gà", "nướng", "cỏ", "xạ", "hương"]

    def test_empty_text_yields_no_tokens(self):
        assert tokenize("") == []
        assert tokenize("   ,.!  ") == []


class TestBM25Index:
    def test_idf_ranks_rare_terms_above_ubiquitous_ones(self):
        index = BM25Index(
            {
                "a": "và tin tức thời sự",
                "b": "và bóng đá",
                "c": "và nấu ăn",
                "d": "và thời tiết",
            }
        )
        # "và" is in every document -> near-zero IDF; "bóng" is in one.
        assert index.idf["và"] < index.idf["bóng"]
        assert index.idf["và"] == pytest.approx(0.0, abs=0.2)

    def test_score_is_bounded_in_unit_interval(self):
        index = BM25Index({"a": "gà nướng gà nướng gà", "b": "bóng đá"})
        for doc in ("a", "b"):
            assert 0.0 <= index.score(["gà", "nướng"], doc) <= 1.0

    def test_rare_term_match_outscores_common_term_match(self):
        docs = {f"v{i}": "chương trình thời sự" for i in range(20)}
        docs["rare"] = "chương trình xiếc"
        index = BM25Index(docs)
        # Both match "chương trình"; only `rare` matches the discriminating term.
        assert index.score(["chương", "trình", "xiếc"], "rare") > index.score(
            ["chương", "trình", "xiếc"], "v0"
        )

    def test_unknown_query_terms_do_not_deflate_the_score(self):
        index = BM25Index({"a": "gà nướng", "b": "bóng đá"})
        base = index.score(["gà"], "a")
        with_noise = index.score(["gà", "zzzznotacorpusterm"], "a")
        assert with_noise == pytest.approx(base)

    def test_no_matching_terms_scores_zero(self):
        index = BM25Index({"a": "gà nướng"})
        assert index.score(["bóng"], "a") == 0.0
        assert index.score([], "a") == 0.0

    def test_unknown_document_scores_zero(self):
        index = BM25Index({"a": "gà nướng"})
        assert index.score(["gà"], "missing") == 0.0

    def test_length_normalization_favors_the_concise_document(self):
        index = BM25Index({"short": "gà nướng", "long": "gà nướng " + "chuyện khác " * 50})
        assert index.score(["gà", "nướng"], "short") > index.score(["gà", "nướng"], "long")

    def test_empty_corpus_does_not_divide_by_zero(self):
        index = BM25Index({})
        assert len(index) == 0
        assert index.score(["gà"], "a") == 0.0


class TestMetadataBoost:
    def test_bm25_mode_separates_what_overlap_ties(self):
        store = _store(
            grilled="GÀ NƯỚNG CỎ XẠ HƯƠNG",
            soup="CANH GÀ BÍ XANH MÓN NGON MỖI NGÀY",
        )
        tokens = set(tokenize("gà nướng"))
        # Overlap sees "some query token present" and cannot rank these apart
        # on the grilled-vs-soup distinction the query is actually about.
        assert metadata_boost(tokens, store, "grilled", mode="bm25") > metadata_boost(
            tokens, store, "soup", mode="bm25"
        )

    def test_short_tokens_now_reach_the_boost_at_all(self):
        store = _store(red_bike="xe máy màu đỏ", blue_car="ô tô màu xanh")
        tokens = set(tokenize("xe đỏ"))
        # Under the old len>2 tokenizer both of these were 0.0: "xe" and "đỏ"
        # were discarded before they ever reached the index.
        assert metadata_boost(tokens, store, "red_bike", mode="bm25") > 0.0
        assert metadata_boost(tokens, store, "red_bike") > metadata_boost(tokens, store, "blue_car")

    def test_overlap_mode_still_available_for_ablation(self):
        store = _store(a="gà nướng")
        tokens = set(tokenize("gà nướng"))
        assert metadata_boost(tokens, store, "a", mode="overlap") == pytest.approx(1.0)

    def test_empty_query_tokens_give_no_boost(self):
        store = _store(a="gà nướng")
        assert metadata_boost(set(), store, "a") == 0.0

    def test_unknown_lexical_mode_is_rejected(self):
        store = _store(a="gà nướng")
        with pytest.raises(ValueError, match="unknown lexical mode"):
            metadata_boost({"gà"}, store, "a", mode="tfidf")

    def test_video_without_metadata_scores_zero_in_both_modes(self):
        store = _store(a="gà nướng")
        for mode in ("bm25", "overlap"):
            assert metadata_boost({"gà"}, store, "no_such_video", mode=mode) == 0.0
