"""Sentence-aware splitting of over-budget query text (backend.aic.query_chunk)."""

from __future__ import annotations

from backend.aic.query_chunk import split_for_context


def _words(text: str) -> int:
    """Word-count stand-in for a real tokenizer — keeps these tests model-free."""
    return len(text.split())


class TestFitsAlready:
    def test_short_text_returns_single_unchanged_chunk(self):
        text = "a news anchor in a television studio"
        assert split_for_context(text, max_tokens=75, count_tokens=_words) == [text]

    def test_text_exactly_at_budget_is_not_split(self):
        text = " ".join(f"w{i}" for i in range(10))
        assert split_for_context(text, max_tokens=10, count_tokens=_words) == [text]

    def test_blank_text_returns_itself(self):
        assert split_for_context("", max_tokens=10, count_tokens=_words) == [""]
        assert split_for_context("   ", max_tokens=10, count_tokens=_words) == [""]


class TestSentencePacking:
    def test_splits_on_sentence_boundaries_when_over_budget(self):
        text = "One two three. Four five six. Seven eight nine."
        chunks = split_for_context(text, max_tokens=4, count_tokens=_words)
        assert len(chunks) > 1
        for chunk in chunks:
            assert _words(chunk) <= 4

    def test_no_word_is_lost_across_chunks(self):
        text = "One two three four. Five six seven eight. Nine ten eleven twelve."
        chunks = split_for_context(text, max_tokens=5, count_tokens=_words)
        rejoined_words = " ".join(chunks).split()
        assert rejoined_words == text.split()

    def test_packs_multiple_short_sentences_into_one_chunk(self):
        text = "Hi. Bye. Ok."
        chunks = split_for_context(text, max_tokens=10, count_tokens=_words)
        # All three tiny sentences fit comfortably in one 10-token chunk.
        assert len(chunks) == 1


class TestOversizedSentence:
    def test_single_sentence_over_budget_splits_on_clauses(self):
        text = "A long clause here, another clause there, and a third clause too."
        chunks = split_for_context(text, max_tokens=4, count_tokens=_words)
        assert len(chunks) > 1
        for chunk in chunks:
            assert _words(chunk) <= 4

    def test_clause_still_over_budget_falls_back_to_words(self):
        # No sentence or clause punctuation at all -- a genuine run-on.
        text = "one two three four five six seven eight nine ten"
        chunks = split_for_context(text, max_tokens=3, count_tokens=_words)
        assert len(chunks) == 4  # ceil(10 / 3)
        for chunk in chunks:
            assert _words(chunk) <= 3
        assert " ".join(chunks) == text

    def test_single_token_wider_than_budget_is_passed_through_unmutilated(self):
        # An unsplittable single "word" (e.g. a URL/hashtag) wider than budget:
        # nothing more to cut without mangling it, so it passes through whole.
        text = "supercalifragilisticexpialidocious"
        chunks = split_for_context(text, max_tokens=1, count_tokens=lambda t: len(t))
        assert chunks == [text]


class TestRealisticLongQuery:
    def test_a_148_token_aic_style_description_splits_within_budget(self):
        text = (
            "On an outdoor stage, a lion team is performing the lion dance on poles. "
            "A man in a red coat stood low as a support, and the white unicorn leapt "
            "up above the two iron pillars. To the right of the frame is a crowded "
            "stand, many holding camera phones. The back is covered with trees. "
            "The top right corner has the HTV Sports logo."
        )
        max_tokens = 55
        chunks = split_for_context(text, max_tokens=max_tokens, count_tokens=_words)
        assert len(chunks) > 1
        for chunk in chunks:
            assert _words(chunk) <= max_tokens
        # The distinguishing tail detail (the logo) must survive in some chunk
        # -- the entire point of chunking instead of silent truncation.
        assert any("HTV Sports logo" in chunk for chunk in chunks)
