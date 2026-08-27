"""Lexical scoring over BTC video metadata — BM25, not token overlap.

The metadata channel is the one non-visual signal that ships complete for
batch 1 (873/873 ``media-info/*.json``), so it is worth scoring properly.
``retrieval.metadata_boost`` originally used *token overlap*: the fraction of
query tokens appearing anywhere in a video's metadata text, with tokens of
length <= 2 discarded. Two things were wrong with that on this corpus:

1. **The length filter is an English heuristic on a monosyllabic language.**
   Measured over all 873 metadata files, ``len(t) > 2`` discards 15.7% of
   tokens, and the discarded set is not stopwords — it is ``ăn``, ``ẩm``,
   ``vị``, ``gà``, ``ký``, ``mê``, ``lạ``, ``tv``, ``vn``. Vietnamese content
   words are routinely one syllable of two or three characters.

2. **No IDF.** Overlap counts ``và`` ("and", in nearly every description)
   exactly as much as a rare proper noun. The rare term is the one that
   actually identifies a video.

BM25 fixes both without a stopword list: a term appearing in almost every
document earns an IDF near zero and stops mattering on its own, so no token
has to be dropped up front and nothing content-bearing gets thrown away.
Document-length normalization additionally stops a video with a 4,000-word
description from outranking a precise short title purely on term count.

The score is normalized into ``[0, 1]`` by the query's own maximum attainable
BM25 mass, so it is a drop-in replacement for the overlap fraction and keeps
``METADATA_BOOST_WEIGHT`` on the same scale it was tuned (such as it was —
the weight itself is still unvalidated, see P2-05 in docs/Reports/Round1/Problem.md).
This stays a *soft additive boost*, never a filter (§6.1 H4).
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

# Okapi BM25 parameters. k1 controls term-frequency saturation, b controls how
# strongly document length is normalized. These are the standard defaults; the
# corpus is 873 short documents, which is not enough signal to justify tuning
# them without real GT.
BM25_K1 = 1.5
BM25_B = 0.75

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)

# This normalization is intentionally separate from ``tokenize``.  Metadata
# scoring is already production behavior; changing its tokens in the name of a
# future OCR channel would change existing ranking defaults before benchmark.
OCR_LEXICAL_NORMALIZATION_VERSION = "aic-ocr-lexical-v1"


def normalize_ocr_text(text: str) -> str:
    """Lowercase and accent-fold text under the explicit OCR v1 contract."""
    decomposed = unicodedata.normalize("NFD", text.lower()).replace("đ", "d")
    folded = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
    return unicodedata.normalize("NFC", folded)


def tokenize_ocr(text: str) -> list[str]:
    """Tokens for a future OCR index; does not alter metadata tokenization."""
    return _TOKEN_RE.findall(normalize_ocr_text(text))


@dataclass(frozen=True)
class LexicalHit:
    """One deterministic ranked-search result."""

    doc_id: str
    score: float


def tokenize(text: str) -> list[str]:
    """Lowercased word tokens, NFC-normalized, **no minimum length**.

    Unlike the previous ``len(t) > 2`` tokenizer this keeps single- and
    two-character tokens, because in Vietnamese those carry meaning (``gà``,
    ``xe``, ``đỏ``). Frequency-based downweighting is BM25's job, not the
    tokenizer's.
    """
    return [t.lower() for t in _TOKEN_RE.findall(unicodedata.normalize("NFC", text))]


class BM25Index:
    """BM25 over a small set of documents, keyed by an arbitrary id.

    Built once per process from ``MediaInfoStore`` (873 docs for batch 1), so
    plain dicts are the right structure — this is not a scale problem.
    """

    def __init__(self, documents: dict[str, str]) -> None:
        self.doc_len: dict[str, int] = {}
        self.term_freq: dict[str, dict[str, int]] = {}  # term -> {doc_id: tf}

        for doc_id, text in documents.items():
            tokens = tokenize(text)
            self.doc_len[doc_id] = len(tokens)
            counts: dict[str, int] = {}
            for tok in tokens:
                counts[tok] = counts.get(tok, 0) + 1
            for tok, tf in counts.items():
                self.term_freq.setdefault(tok, {})[doc_id] = tf

        self.n_docs = len(documents)
        total_len = sum(self.doc_len.values())
        self.avg_doc_len = total_len / self.n_docs if self.n_docs else 0.0

        # Robertson/Sparck-Jones IDF with the +1 guard, so it is always
        # positive and a term present in every document decays to ~0 rather
        # than going negative and actively penalizing a match.
        self.idf: dict[str, float] = {}
        for term, postings in self.term_freq.items():
            df = len(postings)
            self.idf[term] = math.log(1.0 + (self.n_docs - df + 0.5) / (df + 0.5))

    def __len__(self) -> int:
        return self.n_docs

    def score(self, query_tokens: Iterable[str], doc_id: str) -> float:
        """BM25 of ``doc_id`` against the query, normalized into ``[0, 1]``.

        The normalizer is the query's own ceiling — ``Σ idf(t) * (k1 + 1)``,
        the limit of the BM25 term as ``tf -> ∞`` — so 1.0 means "this document
        saturates every query term that exists in the corpus at all". Query
        terms absent from the whole corpus contribute to neither side, which
        keeps an unmatchable term from silently deflating every video's score.
        """
        terms = {t for t in query_tokens if t in self.idf}
        if not terms or doc_id not in self.doc_len:
            return 0.0

        dl = self.doc_len[doc_id]
        norm = BM25_K1 * (
            1.0 - BM25_B + BM25_B * (dl / self.avg_doc_len if self.avg_doc_len else 1.0)
        )

        total = 0.0
        ceiling = 0.0
        for term in terms:
            idf = self.idf[term]
            ceiling += idf * (BM25_K1 + 1.0)
            tf = self.term_freq[term].get(doc_id, 0)
            if tf:
                total += idf * (tf * (BM25_K1 + 1.0)) / (tf + norm)

        return total / ceiling if ceiling else 0.0

    def search(self, query_tokens: Iterable[str], *, top_k: int) -> list[LexicalHit]:
        """Return at most ``top_k`` positive BM25 hits in deterministic order.

        Only documents in a query term's posting list are scored.  Callers do
        not need access to ``term_freq`` and an empty/OOV query therefore
        returns immediately.  Exact-score ties break by ``doc_id`` ascending,
        which is stable across input dictionary order and Python processes.
        """
        if top_k < 1:
            raise ValueError("top_k must be positive")
        terms = sorted({term for term in query_tokens if term in self.idf})
        if not terms:
            return []

        candidate_ids: set[str] = set()
        for term in terms:
            candidate_ids.update(self.term_freq[term])

        ranked = [
            LexicalHit(doc_id=doc_id, score=self.score(terms, doc_id)) for doc_id in candidate_ids
        ]
        ranked = [hit for hit in ranked if hit.score > 0.0]
        ranked.sort(key=lambda hit: (-hit.score, hit.doc_id))
        return ranked[:top_k]
