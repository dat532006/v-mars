"""The 100-Slot Answer Builder.

Implements the tactical consequences of the R@k scoring model (strategy doc
§2.2):

- H1: always fill all 100 slots — there is no wrong-answer penalty at this
  round, so an empty slot is strictly worse than any guess.
- H2: rank only matters at the five official thresholds {1, 5, 20, 50, 100}.
  Moving an answer from rank 47 to rank 22 is worth nothing; crossing a
  threshold is worth a full tier jump. So we fill **tiers**, not a single
  flat ranking.
- H3: because R@k is a max over the tier, two frames from the same shot are
  the same "vote" — they win or lose together. Slots must be diversified
  across shots; only once distinct shots run out do we allow repeats, and we
  allow that first in the cheapest, last tier.
- H4: recall@100 is worth exactly as much as precision@1 per threshold
  crossed, and is far cheaper to buy — so the candidate pool feeding this
  module should be generated wide (thousands), never pre-pruned.

Tier sizes are derived from ``scoring.RANK_THRESHOLDS`` so the two modules can
never drift apart: sizes = diffs of thresholds = (1, 4, 15, 30, 50).
"""

from __future__ import annotations

from backend.aic.retrieval import Candidate
from backend.aic.scoring import RANK_THRESHOLDS


def tier_sizes_from_thresholds(thresholds: tuple[int, ...] = RANK_THRESHOLDS) -> tuple[int, ...]:
    """Convert cumulative rank thresholds (1,5,20,50,100) to tier sizes (1,4,15,30,50)."""
    sizes: list[int] = []
    prev = 0
    for t in thresholds:
        sizes.append(t - prev)
        prev = t
    return tuple(sizes)


DEFAULT_TIER_SIZES: tuple[int, ...] = tier_sizes_from_thresholds()


def fill_slots(
    candidates: list[Candidate],
    tier_sizes: tuple[int, ...] = DEFAULT_TIER_SIZES,
) -> list[Candidate]:
    """Fill up to ``sum(tier_sizes)`` answer slots from a ranked candidate pool.

    ``candidates`` must already be sorted best-first (retrieval.py does this).
    Within every tier except the last, each pick must come from a shot not yet
    used by any earlier slot (H3). Only the final tier allows revisiting a
    used shot — never the exact same ``(video_id, frame_id)`` twice, since a
    literal duplicate answer wastes a slot for zero extra coverage.

    If the candidate pool exhausts distinct shots before a non-final tier is
    filled (small corpus / narrow query), that tier also falls back to
    allowing shot reuse rather than leaving submitted slots empty — an empty
    slot is never better than a repeated guess (H1).

    Returns the ordered list of chosen candidates (rank 0 = slot 1).
    """
    used_shots: set[tuple[str, int]] = set()
    used_frames: set[tuple[str, int]] = set()
    result: list[Candidate] = []

    for size in tier_sizes:
        filled = 0

        # Pass 1: prefer a candidate from a shot not yet represented.
        for c in candidates:
            if filled >= size:
                break
            key = (c.video_id, c.frame_id)
            if key in used_frames or c.shot_key in used_shots:
                continue
            result.append(c)
            used_frames.add(key)
            used_shots.add(c.shot_key)
            filled += 1

        # Pass 2: tier still short — allow shot reuse (expected in the last
        # tier by design; any earlier tier only falls back here when the pool
        # is too small to keep diversifying, which still beats an empty slot).
        if filled < size:
            for c in candidates:
                if filled >= size:
                    break
                key = (c.video_id, c.frame_id)
                if key in used_frames:
                    continue
                result.append(c)
                used_frames.add(key)
                filled += 1

    return result
