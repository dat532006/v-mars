"""Channel-neutral candidate-pool union primitive.

This is pre-T3.2 preparation only: it accepts already-resolved authoritative
``CorpusRow`` objects and performs no retrieval, artifact loading, scoring, or
production routing.  A future supplemental channel can therefore be tested for
pool semantics without gaining a call path into the current search service.
"""

from __future__ import annotations

from collections.abc import Sequence

from backend.aic.corpus import CorpusRow


def union_ranked_candidate_rows(
    visual_rows: Sequence[CorpusRow],
    supplemental_rows: Sequence[CorpusRow],
    *,
    max_candidates: int,
) -> list[CorpusRow]:
    """Union resolved rows, deduplicated by final submission identity.

    Visual order is primary and supplemental-only rows follow their supplied
    rank order.  The canonical final identity is ``(video_id, frame_idx)``;
    distinct BTC ordinals resolving to the same frame produce one candidate.

    The empty-supplemental fast path is deliberate: gate-off behavior returns
    the exact visual row objects in the exact baseline order, including any
    pre-existing visual duplicates.  This helper must not become a covert
    baseline cleanup.
    """
    if max_candidates < 1:
        raise ValueError("max_candidates must be positive")
    if not supplemental_rows:
        return list(visual_rows[:max_candidates])

    merged: list[CorpusRow] = []
    seen: set[tuple[str, int]] = set()
    for row in (*visual_rows, *supplemental_rows):
        identity = (row.video_id, row.frame_idx)
        if identity in seen:
            continue
        seen.add(identity)
        merged.append(row)
        if len(merged) >= max_candidates:
            break
    return merged
