"""TRAKE temporal order (P1-02) and confidence-aware ranking (P1-03).

The monotonic filter must drop time-inverted tuples. The expected_gain ranking
must never do worse than Hamming in expected Final Score on the reproduced
counterexample, verified against an exhaustive oracle over the true event
probabilities.
"""

from __future__ import annotations

import itertools
import random
import unittest

from backend.aic.corpus import CorpusRow
from backend.aic.retrieval import Candidate
from backend.aic.scoring import RANK_THRESHOLDS, final_score
from backend.aic.trake import build_trake_answers, generate_index_tuples


def _cand(video: str, n: int, frame: int, score: float) -> Candidate:
    return Candidate(
        row=CorpusRow(row=n, video_id=video, n=n, frame_idx=frame, pts_time=float(n), shot_id=0),
        score=score,
    )


class MonotonicFilterTests(unittest.TestCase):
    def test_time_inverted_tuple_is_dropped(self) -> None:
        # Event 0 window includes a late frame, event 1 an early one -> the naive
        # all-best would be time-inverted; monotonic must not emit it.
        event_candidates = [
            [_cand("v1", 5, 500, 0.9), _cand("v1", 1, 100, 0.1)],  # event 0: best is n=5
            [_cand("v1", 2, 200, 0.9), _cand("v1", 6, 600, 0.1)],  # event 1: best is n=2 (< 5!)
        ]
        answers = build_trake_answers("v1", event_candidates, monotonic=True)
        for a in answers:
            assert a.frame_ids[0] < a.frame_ids[1], f"time-inverted tuple emitted: {a.frame_ids}"
        assert answers, "no monotonic tuple survived, but one exists (100 < 200 / 100 < 600)"

    def test_monotonic_off_reproduces_inversion(self) -> None:
        event_candidates = [
            [_cand("v1", 5, 500, 0.9)],
            [_cand("v1", 2, 200, 0.9)],
        ]
        answers = build_trake_answers("v1", event_candidates, monotonic=False)
        assert answers[0].frame_ids == (500, 200)  # inverted, as before the fix

    def test_all_disjoint_ranges_keep_every_tuple(self) -> None:
        # event j strictly below event j+1 -> every tuple already monotonic
        event_candidates = [
            [_cand("v1", j * 10 + i, 100 + j * 10 + i, 1.0 - i * 0.1) for i in range(3)]
            for j in range(3)
        ]
        mono = build_trake_answers("v1", event_candidates, monotonic=True)
        no_mono = build_trake_answers("v1", event_candidates, monotonic=False)
        assert len(mono) == len(no_mono)


def _expected_final(order: list[tuple[int, ...]], probs: list[list[float]]) -> float:
    """Exact expected Final Score of a tuple ordering under independent per-event
    correctness with probability ``probs[j][idx]``.

    Enumerates the joint correctness outcomes (small event/depth counts), and for
    each computes R@k = max R-Score over the first k tuples, Final = mean R@k.
    """
    n_events = len(probs)
    depths = [len(p) for p in probs]
    # Each event independently lands on one of its candidate indices (or none).
    # Model: event j's *true* frame equals candidate idx with prob probs[j][idx];
    # remaining mass = event unmatched by any candidate.
    total_exp = 0.0
    # Enumerate the true index per event: 0..depth-1 or "miss" (index == depth).
    choices = [list(range(d)) + [d] for d in depths]
    for truth in itertools.product(*choices):
        p = 1.0
        for j, t in enumerate(truth):
            p *= probs[j][t] if t < depths[j] else max(0.0, 1.0 - sum(probs[j]))
        if p == 0.0:
            continue
        rscores = []
        for tup in order:
            hits = sum(1 for j in range(n_events) if tup[j] == truth[j])
            rscores.append(hits / n_events)
        total_exp += p * final_score(rscores, RANK_THRESHOLDS)
    return total_exp


class ExpectedGainOracleTests(unittest.TestCase):
    def test_reproduced_counterexample_prefers_uncertain_event(self) -> None:
        # E-05: event 0 top guess p=0.51 (coin flip), event 1 top guess p=0.99.
        probs = [[0.51, 0.49], [0.99, 0.01]]
        eg = generate_index_tuples([2, 2], strategy="expected_gain", event_probs=probs)
        # After the all-best (0,0), expected_gain must change the *uncertain*
        # event 0 first -> second tuple is (1,0), not (0,1) as Hamming gives.
        assert eg[0] == (0, 0)
        assert eg[1] == (1, 0)

    def test_expected_gain_not_worse_than_hamming_on_counterexample(self) -> None:
        probs = [[0.51, 0.49], [0.99, 0.01]]
        ham = generate_index_tuples([2, 2], strategy="hamming")
        eg = generate_index_tuples([2, 2], strategy="expected_gain", event_probs=probs)
        assert _expected_final(eg, probs) >= _expected_final(ham, probs) - 1e-12

    def test_expected_gain_is_a_net_win_across_random_distributions(self) -> None:
        # Honest claim: expected_gain is a GREEDY approximation, so it is not a
        # per-case universal win over Hamming (it can lose by epsilon on flat,
        # near-tie distributions). What holds is an aggregate net benefit and a
        # large win/loss asymmetry. This mirrors the real limitation recorded in
        # docs/Reports/Round1/Problem.md: the strategy is unvalidated on real GT and
        # ships default-OFF.
        rng = random.Random(1234)
        eg_total = ham_total = 0.0
        wins = losses = 0
        for _ in range(200):
            depths = [rng.randint(2, 3) for _ in range(rng.randint(2, 3))]
            probs = []
            for d in depths:
                raw = sorted((rng.random() for _ in range(d)), reverse=True)
                s = sum(raw) + rng.random()  # leave some "miss" mass
                probs.append([x / s for x in raw])
            ham = generate_index_tuples(depths, strategy="hamming")
            eg = generate_index_tuples(depths, strategy="expected_gain", event_probs=probs)
            e, h = _expected_final(eg, probs), _expected_final(ham, probs)
            eg_total += e
            ham_total += h
            wins += e > h + 1e-12
            losses += e < h - 1e-12
        assert eg_total >= ham_total  # net aggregate benefit
        assert wins > 5 * losses  # wins dominate losses by a wide margin

    def test_expected_gain_requires_probs(self) -> None:
        with self.assertRaises(ValueError):
            generate_index_tuples([2, 2], strategy="expected_gain")

    def test_unknown_strategy_raises(self) -> None:
        with self.assertRaises(ValueError):
            generate_index_tuples([2, 2], strategy="nonsense")


if __name__ == "__main__":
    unittest.main()
