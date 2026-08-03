"""TRAKE candidate generation — Cartesian hedge with Hamming-distance ordering.

TRAKE (strategy doc §6.3) has two stages: (1) retrieve the one correct video —
wrong video means a guaranteed 0 for the whole query, so that stage reuses the
KIS/QA retrieval path — and (2) within that video, pick one frame per event
moment in a structured sequence.

For stage 2, with N event moments and per-event candidate depth d_j, the full
Cartesian product has ``prod(d_j)`` tuples. Choosing depths so the product is
<= 100 means: **if the true frame for every event is anywhere in that event's
candidate list, a perfect-score tuple exists somewhere in our 100 slots.**

Ordering matters and is *not* "sort by joint probability" — TRAKE gives
additive partial credit across events (rules 2.1.3: score = fraction of
events matched), so the right objective is to spread coverage of
**single-event failures** across the front of the ranking. We therefore order
tuples by **Hamming distance** from the "best guess for every event" tuple:
slot 1 is all-best, the next slots each change exactly one event to its next
candidate (covering every "this one event's guess was wrong" scenario), then
two events, and so on. This pushes expected score into the R@1/R@5 tiers where
the scoring thresholds actually reward it.
"""

from __future__ import annotations

from itertools import product as cartesian_product

from backend.aic.retrieval import Candidate
from backend.aic.scoring import TrakeAnswer


def depth_plan(n_events: int, max_total: int = 100) -> list[int]:
    """Greedily balanced per-event candidate depths with ``prod(depths) <= max_total``.

    Starts every event at depth 1 and repeatedly grows whichever event
    currently has the smallest depth, stopping the moment the next growth
    would exceed ``max_total``. This reproduces the worked examples in the
    strategy doc exactly (as a multiset of depths):

        N=3 -> {4, 5, 5}   (100 tuples)
        N=4 -> {3, 3, 3, 3} (81 tuples)
        N=5 -> {2, 2, 2, 3, 3} (72 tuples)
        N=6 -> {2, 2, 2, 2, 2, 3} (96 tuples)
    """
    if n_events <= 0:
        return []
    depths = [1] * n_events

    def _product(values: list[int]) -> int:
        total = 1
        for v in values:
            total *= v
        return total

    while True:
        min_idx = min(range(n_events), key=lambda i: depths[i])
        trial = list(depths)
        trial[min_idx] += 1
        if _product(trial) > max_total:
            break
        depths = trial
    return depths


def generate_index_tuples(
    depths: list[int],
) -> list[tuple[int, ...]]:
    """All index combinations across events, ordered by Hamming distance from
    the all-zero (all-best) tuple, then by total index sum, then lexically.

    Index 0 in any event position means "that event's top-ranked candidate".
    """
    ranges = [range(d) for d in depths]
    tuples = list(cartesian_product(*ranges))

    def hamming(t: tuple[int, ...]) -> int:
        return sum(1 for x in t if x != 0)

    tuples.sort(key=lambda t: (hamming(t), sum(t), t))
    return tuples


def build_trake_answers(
    video_id: str,
    event_candidates: list[list[Candidate]],
    max_total: int = 100,
) -> list[TrakeAnswer]:
    """Build the ranked list of TRAKE answers for one (already-retrieved) video.

    ``event_candidates[j]`` is the ranked (best-first) candidate list for
    event moment ``j``, already scoped to ``video_id`` (stage-1 retrieval is
    assumed done by the caller — this function only handles stage 2:
    within-video temporal alignment).
    """
    n_events = len(event_candidates)
    if n_events == 0:
        return []

    raw_depths = depth_plan(n_events, max_total)
    # Clip each event's depth to however many candidates are actually available.
    depths = [min(d, len(cands)) if cands else 0 for d, cands in zip(raw_depths, event_candidates)]
    if any(d == 0 for d in depths):
        return []  # an event with zero candidates cannot form any valid tuple

    answers: list[TrakeAnswer] = []
    for idx_tuple in generate_index_tuples(depths):
        frame_ids = tuple(event_candidates[j][idx].frame_id for j, idx in enumerate(idx_tuple))
        answers.append(TrakeAnswer(video_id=video_id, frame_ids=frame_ids))
    return answers
