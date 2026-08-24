"""Retrieval — vector search over the corpus with soft metadata boosting.

Design principle (strategy doc §6.1, H4): metadata is a **soft boost**, never
a hard filter. A hard filter can silently remove the correct answer from the
candidate set; under the R@k scoring model recall is worth far more than
precision, so we only ever widen, never prune, on metadata signals.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from backend.aic.corpus import Corpus, CorpusRow
from backend.aic.lexical import tokenize
from backend.aic.media_info import MediaInfoStore
from backend.aic.objects import ObjectIndex

# Soft boost added to cosine score when the query's lexical tokens appear in
# a video's metadata search_text. Small relative to typical cosine score
# spread (0.2-0.4) so it nudges ranking without dominating it.
METADATA_BOOST_WEIGHT = 0.05

# How the metadata boost scores a query against a video's metadata text:
#   "bm25"    - IDF-weighted, length-normalized (default; see backend/aic/lexical.py)
#   "overlap" - the original unweighted fraction-of-query-tokens-present
# Both return a value in [0, 1] and are scaled by METADATA_BOOST_WEIGHT, so
# this is a straight A/B knob for the ablation P2-05 asks for once GT exists.
LEXICAL_MODES = ("bm25", "overlap")
DEFAULT_LEXICAL_MODE = "bm25"

# Soft boost added when the query's lexical tokens appear in this exact
# keyframe's detected object labels (backend/aic/objects.py). Weighted below
# METADATA_BOOST_WEIGHT: metadata (title/description) is verified BTC data
# for every video, while object detections are lower-precision Faster R-CNN
# output at per-keyframe granularity — a smaller nudge, same recall-first
# soft-boost-only design (never a hard filter — see module docstring).
OBJECT_BOOST_WEIGHT = 0.03


def _tokenize(text: str) -> set[str]:
    """Distinct lexical tokens of ``text``.

    Delegates to ``lexical.tokenize``, which keeps short tokens — the old
    ``len(t) > 2`` rule dropped 15.7% of the Vietnamese metadata vocabulary
    (``gà``, ``ăn``, ``vị``, ``tv``) along with the stopwords it was aimed at.
    """
    return set(tokenize(text))


@dataclass(frozen=True)
class Candidate:
    """One retrieval candidate: a corpus row with its score and identity.

    ``frame_override`` lets a caller submit a frame_id *other* than the anchor
    keyframe's own — an interpolated id between two keyframes (see
    ``densify.expand_anchor``). It is ``None`` for an ordinary keyframe
    candidate, which is every candidate the KIS/Q&A path produces; only TRAKE's
    opt-in frame densification sets it. The row is still carried so temporal
    ordering, shot identity and provenance keep working.
    """

    row: CorpusRow
    score: float
    frame_override: int | None = None

    @property
    def video_id(self) -> str:
        return self.row.video_id

    @property
    def frame_id(self) -> int:
        return self.row.frame_idx if self.frame_override is None else self.frame_override

    @property
    def is_interpolated(self) -> bool:
        """True when this candidate's frame_id has no shipped keyframe (Q-05)."""
        return self.frame_override is not None and self.frame_override != self.row.frame_idx

    @property
    def shot_key(self) -> tuple[str, int]:
        return (self.row.video_id, self.row.shot_id)


def metadata_boost(
    query_tokens: set[str],
    media: MediaInfoStore,
    video_id: str,
    mode: str = DEFAULT_LEXICAL_MODE,
) -> float:
    """Lexical match of the query against a video's metadata text, in [0, 1].

    ``mode="bm25"`` (default) weights each query term by IDF and normalizes by
    document length, so a hit on a rare proper noun outweighs a hit on ``và``.
    ``mode="overlap"`` is the original unweighted token-overlap fraction, kept
    so the two can be compared head to head on real GT.
    """
    if not query_tokens:
        return 0.0
    if mode == "bm25":
        return media.bm25.score(query_tokens, video_id)
    if mode != "overlap":
        raise ValueError(f"unknown lexical mode: {mode!r} (use one of {LEXICAL_MODES})")

    info = media.get(video_id)
    if info is None:
        return 0.0
    haystack = _tokenize(info.search_text)
    if not haystack:
        return 0.0
    hits = len(query_tokens & haystack)
    return hits / len(query_tokens)


def object_boost(query_tokens: set[str], objects: ObjectIndex, video_id: str, n: int) -> float:
    """Fraction of query tokens found in this exact keyframe's object labels, in [0, 1]."""
    if not query_tokens:
        return 0.0
    labels = objects.get(video_id, n)
    if not labels:
        return 0.0
    haystack = _tokenize(" ".join(labels))
    if not haystack:
        return 0.0
    hits = len(query_tokens & haystack)
    return hits / len(query_tokens)


def _search_hits(
    query_vec: np.ndarray | Sequence[np.ndarray], corpus: Corpus, top_k: int
) -> list[tuple[int, float]]:
    """Cosine search, optionally max-pooling scores across several query vectors.

    A single vector is the ordinary path. A sequence of vectors is how a
    chunked over-long query (``backend.aic.query_chunk.split_for_context``) is
    searched under ``--query-chunking max``: each chunk is searched
    independently and a row's pooled score is the best score it earned from
    *any* chunk — mirroring the max-over-top-k structure of the R@k metric
    itself (``backend/aic/scoring.py``) rather than averaging chunk scores
    together and diluting whichever single chunk actually named the answer.
    A row missing from one chunk's top_k simply doesn't contribute a score
    from that chunk — top_k is generous enough (thousands) that this is a
    negligible approximation, not a silent drop.
    """
    if isinstance(query_vec, np.ndarray):
        return corpus.search(query_vec, top_k)

    merged: dict[int, float] = {}
    for vec in query_vec:
        for row_idx, score in corpus.search(vec, top_k):
            if row_idx not in merged or score > merged[row_idx]:
                merged[row_idx] = score
    ranked = sorted(merged.items(), key=lambda kv: kv[1], reverse=True)
    return ranked[:top_k]


def score_candidate_rows(
    query_vec: np.ndarray | Sequence[np.ndarray],
    corpus: Corpus,
    rows: Sequence[CorpusRow],
    *,
    query_text: str = "",
    media: MediaInfoStore | None = None,
    boost_weight: float = METADATA_BOOST_WEIGHT,
    objects: ObjectIndex | None = None,
    object_boost_weight: float = OBJECT_BOOST_WEIGHT,
    lexical_mode: str = DEFAULT_LEXICAL_MODE,
) -> list[Candidate]:
    """Score an explicit authoritative row set with the ordinary visual path.

    Supplemental channels may widen the candidate pool, but they do not get to
    invent a visual score.  This helper evaluates those resolved rows against
    the same vector and metadata/object boosts as :func:`retrieve_candidates`.
    It is deliberately separate from that function so the baseline top-k path
    and its numeric ordering remain byte-for-byte untouched when no
    supplemental rows are supplied.
    """
    vectors = [query_vec] if isinstance(query_vec, np.ndarray) else list(query_vec)
    if not vectors:
        raise ValueError("query_vec must contain at least one vector")
    query_tokens = _tokenize(query_text) if query_text else set()
    metadata_cache: dict[str, float] = {}
    candidates: list[Candidate] = []
    for row in rows:
        if row.row < 0 or row.row >= len(corpus.rows):
            raise ValueError(f"candidate row index {row.row} is outside the corpus")
        authoritative = corpus.rows[row.row]
        if (authoritative.video_id, authoritative.n, authoritative.frame_idx) != (
            row.video_id,
            row.n,
            row.frame_idx,
        ):
            raise ValueError(
                f"candidate row {row.row} does not match the authoritative corpus identity"
            )
        score = max(float(corpus.features[row.row] @ vec.astype(np.float32)) for vec in vectors)
        if media is not None and query_tokens:
            if row.video_id not in metadata_cache:
                metadata_cache[row.video_id] = metadata_boost(
                    query_tokens, media, row.video_id, mode=lexical_mode
                )
            score += boost_weight * metadata_cache[row.video_id]
        if objects is not None and query_tokens:
            score += object_boost_weight * object_boost(query_tokens, objects, row.video_id, row.n)
        candidates.append(Candidate(row=row, score=score))
    return candidates


def retrieve_candidates(
    query_vec: np.ndarray | Sequence[np.ndarray],
    corpus: Corpus,
    top_k: int,
    query_text: str = "",
    media: MediaInfoStore | None = None,
    boost_weight: float = METADATA_BOOST_WEIGHT,
    objects: ObjectIndex | None = None,
    object_boost_weight: float = OBJECT_BOOST_WEIGHT,
    lexical_mode: str = DEFAULT_LEXICAL_MODE,
) -> list[Candidate]:
    """Retrieve top_k candidates: cosine search + optional soft metadata/object boosts.

    ``top_k`` should be generous (thousands) — this is the recall stage, not
    the final ranked list. Downstream (slots.py) tier-fills and diversifies
    from this pool; the pool itself must not be pre-pruned. Both boosts are
    additive nudges to the cosine score, never a filter — passing ``objects``
    can only re-rank the pool ``corpus.search`` already returned, never
    shrink it.

    ``query_vec`` is normally a single L2-normalized vector; pass a sequence
    of vectors (one per chunk of an over-budget query) to max-pool across them
    instead — see ``_search_hits``.
    """
    hits = _search_hits(query_vec, corpus, top_k)
    query_tokens = _tokenize(query_text) if query_text else set()

    candidates: list[Candidate] = []
    boost_cache: dict[str, float] = {}
    for row_idx, score in hits:
        row = corpus.rows[row_idx]
        boosted = score
        if media is not None and query_tokens:
            if row.video_id not in boost_cache:
                boost_cache[row.video_id] = metadata_boost(
                    query_tokens, media, row.video_id, mode=lexical_mode
                )
            boosted += boost_weight * boost_cache[row.video_id]
        if objects is not None and query_tokens:
            boosted += object_boost_weight * object_boost(
                query_tokens, objects, row.video_id, row.n
            )
        candidates.append(Candidate(row=row, score=boosted))

    candidates.sort(key=lambda c: c.score, reverse=True)
    return candidates
