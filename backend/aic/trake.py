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

import math
from itertools import product as cartesian_product

from backend.aic.retrieval import Candidate
from backend.aic.scoring import RANK_THRESHOLDS, TrakeAnswer

RANKING_STRATEGIES = ("hamming", "expected_gain")

# Ceiling on the Cartesian product size while deepening to fill the last slots
# (``fill_to_max``). Each growth step re-enumerates the full product, so this
# bounds the regeneration cost; 4x max_total leaves ample room to reach 100
# real tuples after the monotonic filter without runaway enumeration.
MAX_FILL_PRODUCT_FACTOR = 4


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


def _softmax(scores: list[float]) -> list[float]:
    """Numerically stable softmax; empty -> empty, so callers stay total."""
    if not scores:
        return []
    hi = max(scores)
    exps = [math.exp(s - hi) for s in scores]
    total = sum(exps)
    return [e / total for e in exps] if total else [1.0 / len(scores)] * len(scores)


def _outcome_weights(event_probs: list[list[float]]) -> list[tuple[tuple[int, ...], float]]:
    """Enumerate the joint "true index per event" outcomes and their probability.

    Under an independent per-event model, each event's true frame is candidate
    ``idx`` with probability ``event_probs[j][idx]``; the leftover mass is a
    "miss" (no candidate matches), encoded as index == depth. Returns the list of
    ``(truth_tuple, probability)`` with non-zero mass. Used to score a tuple
    ordering's expected Final Score (the objective ``expected_gain`` optimizes).
    """
    depths = [len(p) for p in event_probs]
    choices = [list(range(d)) + [d] for d in depths]
    miss = [max(0.0, 1.0 - sum(p)) for p in event_probs]
    outcomes: list[tuple[tuple[int, ...], float]] = []
    for truth in cartesian_product(*choices):
        p = 1.0
        for j, t in enumerate(truth):
            p *= event_probs[j][t] if t < depths[j] else miss[j]
            if p == 0.0:
                break
        if p > 0.0:
            outcomes.append((truth, p))
    return outcomes


def _rscore_against(tuple_idx: tuple[int, ...], truth: tuple[int, ...], n_events: int) -> float:
    return sum(1 for j in range(n_events) if tuple_idx[j] == truth[j]) / n_events


def _greedy_expected_gain_order(
    tuples: list[tuple[int, ...]],
    event_probs: list[list[float]],
    thresholds: tuple[int, ...] = RANK_THRESHOLDS,
) -> list[tuple[int, ...]]:
    """Greedily order tuples to maximize expected Final Score under the model.

    At each rank, pick the remaining tuple that most raises the expected Final
    Score of the prefix so far, where Final = mean over ``thresholds`` of R@k and
    R@k = max R-Score over the first k answers. This directly optimizes the
    scoring objective (confidence-aware), unlike Hamming which ignores the
    candidate scores. O(T^2 * outcomes); T <= 100 and outcomes is small, so this
    is an offline cost only paid when the caller opts into expected_gain.
    """
    n_events = len(event_probs)
    outcomes = _outcome_weights(event_probs)
    max_rank = thresholds[-1] if thresholds else len(tuples)

    remaining = list(tuples)
    order: list[tuple[int, ...]] = []
    # per_k_best[k][o] = best R-Score for outcome o among tuples placed at
    # positions <= k so far. A tuple placed at position `rank` joins the "first
    # k" set of every threshold k >= rank, so it can improve those columns.
    per_k_best = {k: [0.0] * len(outcomes) for k in thresholds}

    while remaining and len(order) < max_rank:
        rank = len(order) + 1
        active_ks = [k for k in thresholds if k >= rank]
        best_tuple: tuple[int, ...] | None = None
        best_gain = -1.0
        best_state: dict[int, list[float]] = {}
        for cand in remaining:
            gain = 0.0
            state: dict[int, list[float]] = {}
            for k in active_ks:
                base = per_k_best[k]
                updated: list[float] | None = None
                for i, (truth, weight) in enumerate(outcomes):
                    r = _rscore_against(cand, truth, n_events)
                    if r > base[i]:
                        if updated is None:
                            updated = base.copy()
                        gain += weight * (r - base[i])
                        updated[i] = r
                if updated is not None:
                    state[k] = updated
            if gain > best_gain:
                best_gain, best_tuple, best_state = gain, cand, state
        assert best_tuple is not None
        order.append(best_tuple)
        remaining.remove(best_tuple)
        for k, col in best_state.items():
            per_k_best[k] = col

    order.extend(remaining)  # tuples beyond the last threshold keep a stable tail
    return order


def generate_index_tuples(
    depths: list[int],
    strategy: str = "hamming",
    event_probs: list[list[float]] | None = None,
) -> list[tuple[int, ...]]:
    """All index combinations across events, ordered by the chosen strategy.

    Index 0 in any event position means "that event's top-ranked candidate".

    - ``hamming`` (default): order by Hamming distance from the all-best tuple,
      then index sum, then lexically. Spreads single-event-failure coverage but
      ignores how confident each event's top guess is.
    - ``expected_gain``: **greedily** order to maximize expected Final Score under
      an independent per-event softmax model of ``event_probs``. At each rank it
      picks the tuple that most raises the expected max-R@k of the prefix, so it
      hedges the *uncertain* event first — when event A's top guess is a coin
      flip (p≈0.5) and event B's is near certain (p≈0.99), it changes A before B,
      which Hamming does not. Requires ``event_probs``; still puts the all-best
      tuple first.
    """
    ranges = [range(d) for d in depths]
    tuples = list(cartesian_product(*ranges))

    def hamming(t: tuple[int, ...]) -> int:
        return sum(1 for x in t if x != 0)

    if strategy == "hamming":
        tuples.sort(key=lambda t: (hamming(t), sum(t), t))
        return tuples
    if strategy == "expected_gain":
        if event_probs is None:
            raise ValueError("expected_gain ranking requires event_probs")
        return _greedy_expected_gain_order(tuples, event_probs)
    raise ValueError(f"unknown ranking strategy: {strategy!r} (use one of {RANKING_STRATEGIES})")


def _time_key(candidate: Candidate) -> tuple[int, int]:
    """Temporal sort key for a TRAKE candidate: ``(frame_id, keyframe ordinal)``.

    ``frame_id`` leads because it is what actually gets submitted, and once
    frame densification is on, several candidates can share one anchor row
    (same ``n``) while sitting at different frame ids — ordering by ``n`` alone
    would call those simultaneous and throw the tuple away.

    ``n`` breaks ties rather than being dropped, which keeps this exactly
    equivalent to the previous ``n``-only test for ordinary keyframes: measured
    over the real batch-1 corpus, ``frame_idx`` never decreases as ``n``
    increases, but 614 consecutive pairs across 192 videos share a frame_idx.
    Comparing frame_id alone would newly reject those tuples; comparing the
    pair keeps them.
    """
    return (candidate.frame_id, candidate.row.n)


def _strictly_increasing_in_time(chosen: list[Candidate]) -> bool:
    """True iff the chosen candidates are strictly increasing in time."""
    return all(_time_key(chosen[j]) < _time_key(chosen[j + 1]) for j in range(len(chosen) - 1))


def _grow_depths(depths: list[int], available: list[int]) -> list[int] | None:
    """Add one candidate to the shallowest event that still has one spare.

    Same greedy-balance rule as ``depth_plan``, so growing keeps the depths as
    even as the available candidate counts allow. Returns ``None`` when every
    event has already consumed its whole candidate list.
    """
    growable = [j for j in range(len(depths)) if depths[j] < available[j]]
    if not growable:
        return None
    target = min(growable, key=lambda j: (depths[j], j))
    grown = list(depths)
    grown[target] += 1
    return grown


def build_trake_answers(
    video_id: str,
    event_candidates: list[list[Candidate]],
    max_total: int = 100,
    strategy: str = "hamming",
    monotonic: bool = True,
    fill_to_max: bool = True,
) -> list[TrakeAnswer]:
    """Build the ranked list of TRAKE answers for one (already-retrieved) video.

    ``event_candidates[j]`` is the ranked (best-first) candidate list for
    event moment ``j``, already scoped to ``video_id`` (stage-1 retrieval is
    assumed done by the caller — this function only handles stage 2:
    within-video temporal alignment).

    ``monotonic`` (default on, P1-02): drop any tuple whose chosen frames are not
    strictly increasing in time. Stage-2 windows overlap between adjacent events,
    so without this a tuple like frames ``[40, 20, 60]`` (event 1 *before* event
    0) could be emitted, which is never a valid event sequence and drags down the
    R-Score. Filtering can leave fewer than ``prod(depths)`` tuples; that is
    surfaced by the submission validator's slot-count check, not hidden.

    ``strategy`` selects the ranking of the surviving tuples (see
    ``generate_index_tuples``): ``hamming`` (default, unchanged) or
    ``expected_gain`` (confidence-aware).

    ``fill_to_max`` (default on) closes a slot leak: ``depth_plan`` budgets
    ``prod(depths) <= max_total`` *before* the monotonic filter runs, and
    rounding down to a product means N=4 plans only 81 tuples and N=5 only 72
    to begin with. Both then lose more to filtering and to duplicate frame
    tuples. Those unused slots are pure waste — an unfilled rank cannot score.
    So once the planned depths are exhausted, deepen the shallowest event and
    append whatever *new* tuples that yields, until the list reaches
    ``max_total`` or the candidates run out. This is append-only: the tuples
    already emitted keep their exact ranks, so R@1/R@5/R@20 cannot regress.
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
    seen: set[tuple[int, ...]] = set()

    def emit(current: list[int]) -> None:
        """Append every not-yet-seen valid tuple at these depths, in rank order."""
        probs: list[list[float]] | None = None
        if strategy == "expected_gain":
            probs = [
                _softmax([c.score for c in cands[:d]])
                for d, cands in zip(current, event_candidates)
            ]
        for idx_tuple in generate_index_tuples(current, strategy=strategy, event_probs=probs):
            if len(answers) >= max_total:
                return
            chosen = [event_candidates[j][idx] for j, idx in enumerate(idx_tuple)]
            if monotonic and not _strictly_increasing_in_time(chosen):
                continue
            frame_ids = tuple(c.frame_id for c in chosen)
            # Distinct index tuples can land on identical frame ids (keyframes
            # sharing a frame_idx, or two interpolations meeting). A repeated
            # row would burn a slot on an answer already submitted.
            if frame_ids in seen:
                continue
            seen.add(frame_ids)
            answers.append(TrakeAnswer(video_id=video_id, frame_ids=frame_ids))

    emit(depths)

    if fill_to_max:
        available = [len(cands) for cands in event_candidates]
        # Bound the regeneration work: each growth step re-enumerates the whole
        # product, so cap how large that product may get chasing the last slots.
        product_cap = max_total * MAX_FILL_PRODUCT_FACTOR
        current = depths
        while len(answers) < max_total:
            grown = _grow_depths(current, available)
            if grown is None:
                break
            product = 1
            for d in grown:
                product *= d
            if product > product_cap:
                break
            current = grown
            emit(current)

    return answers
