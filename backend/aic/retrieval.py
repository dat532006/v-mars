"""Retrieval — vector search over the corpus with soft metadata boosting.

Design principle (strategy doc §6.1, H4): metadata is a **soft boost**, never
a hard filter. A hard filter can silently remove the correct answer from the
candidate set; under the R@k scoring model recall is worth far more than
precision, so we only ever widen, never prune, on metadata signals.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from backend.aic.corpus import Corpus, CorpusRow
from backend.aic.media_info import MediaInfoStore
from backend.aic.objects import ObjectIndex

# Soft boost added to cosine score when the query's lexical tokens appear in
# a video's metadata search_text. Small relative to typical cosine score
# spread (0.2-0.4) so it nudges ranking without dominating it.
METADATA_BOOST_WEIGHT = 0.05

# Soft boost added when the query's lexical tokens appear in this exact
# keyframe's detected object labels (backend/aic/objects.py). Weighted below
# METADATA_BOOST_WEIGHT: metadata (title/description) is verified BTC data
# for every video, while object detections are lower-precision Faster R-CNN
# output at per-keyframe granularity — a smaller nudge, same recall-first
# soft-boost-only design (never a hard filter — see module docstring).
OBJECT_BOOST_WEIGHT = 0.03

_TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)


def _tokenize(text: str) -> set[str]:
    return {t.lower() for t in _TOKEN_RE.findall(text) if len(t) > 2}


@dataclass(frozen=True)
class Candidate:
    """One retrieval candidate: a corpus row with its score and identity."""

    row: CorpusRow
    score: float

    @property
    def video_id(self) -> str:
        return self.row.video_id

    @property
    def frame_id(self) -> int:
        return self.row.frame_idx

    @property
    def shot_key(self) -> tuple[str, int]:
        return (self.row.video_id, self.row.shot_id)


def metadata_boost(query_tokens: set[str], media: MediaInfoStore, video_id: str) -> float:
    """Fraction of query tokens found in the video's metadata text, in [0, 1]."""
    if not query_tokens:
        return 0.0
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


def retrieve_candidates(
    query_vec: np.ndarray,
    corpus: Corpus,
    top_k: int,
    query_text: str = "",
    media: MediaInfoStore | None = None,
    boost_weight: float = METADATA_BOOST_WEIGHT,
    objects: ObjectIndex | None = None,
    object_boost_weight: float = OBJECT_BOOST_WEIGHT,
) -> list[Candidate]:
    """Retrieve top_k candidates: cosine search + optional soft metadata/object boosts.

    ``top_k`` should be generous (thousands) — this is the recall stage, not
    the final ranked list. Downstream (slots.py) tier-fills and diversifies
    from this pool; the pool itself must not be pre-pruned. Both boosts are
    additive nudges to the cosine score, never a filter — passing ``objects``
    can only re-rank the pool ``corpus.search`` already returned, never
    shrink it.
    """
    hits = corpus.search(query_vec, top_k)
    query_tokens = _tokenize(query_text) if query_text else set()

    candidates: list[Candidate] = []
    boost_cache: dict[str, float] = {}
    for row_idx, score in hits:
        row = corpus.rows[row_idx]
        boosted = score
        if media is not None and query_tokens:
            if row.video_id not in boost_cache:
                boost_cache[row.video_id] = metadata_boost(query_tokens, media, row.video_id)
            boosted += boost_weight * boost_cache[row.video_id]
        if objects is not None and query_tokens:
            boosted += object_boost_weight * object_boost(
                query_tokens, objects, row.video_id, row.n
            )
        candidates.append(Candidate(row=row, score=boosted))

    candidates.sort(key=lambda c: c.score, reverse=True)
    return candidates
