"""Tests for the TRAKE Cartesian hedge generator."""

from __future__ import annotations

import unittest

from backend.aic.corpus import CorpusRow
from backend.aic.retrieval import Candidate
from backend.aic.trake import build_trake_answers, depth_plan, generate_index_tuples


def _candidate(video_id: str, frame_idx: int, score: float) -> Candidate:
    row = CorpusRow(
        row=frame_idx,
        video_id=video_id,
        n=frame_idx + 1,
        frame_idx=frame_idx,
        pts_time=float(frame_idx) / 25.0,
        shot_id=0,
    )
    return Candidate(row=row, score=score)


class DepthPlan(unittest.TestCase):
    def test_n3_matches_strategy_doc(self) -> None:
        depths = depth_plan(3)
        self.assertEqual(sorted(depths), [4, 5, 5])
        self.assertLessEqual(self._product(depths), 100)

    def test_n4_matches_strategy_doc(self) -> None:
        depths = depth_plan(4)
        self.assertEqual(sorted(depths), [3, 3, 3, 3])
        self.assertEqual(self._product(depths), 81)

    def test_n5_matches_strategy_doc(self) -> None:
        depths = depth_plan(5)
        self.assertEqual(sorted(depths), [2, 2, 2, 3, 3])
        self.assertEqual(self._product(depths), 72)

    def test_n6_matches_strategy_doc(self) -> None:
        depths = depth_plan(6)
        self.assertEqual(sorted(depths), [2, 2, 2, 2, 2, 3])
        self.assertEqual(self._product(depths), 96)

    def test_never_exceeds_max_total(self) -> None:
        for n in range(1, 10):
            depths = depth_plan(n, max_total=100)
            self.assertLessEqual(self._product(depths), 100)

    def test_zero_events(self) -> None:
        self.assertEqual(depth_plan(0), [])

    @staticmethod
    def _product(values: list[int]) -> int:
        total = 1
        for v in values:
            total *= v
        return total


class IndexTupleOrdering(unittest.TestCase):
    def test_first_tuple_is_all_best(self) -> None:
        tuples = generate_index_tuples([3, 3, 3])
        self.assertEqual(tuples[0], (0, 0, 0))

    def test_single_event_changes_come_before_multi_event_changes(self) -> None:
        tuples = generate_index_tuples([3, 3, 3, 3])
        hammings = [sum(1 for x in t if x != 0) for t in tuples]
        # Hamming distances must be non-decreasing across the ranked list.
        self.assertEqual(hammings, sorted(hammings))

    def test_n4_depth3_has_8_hamming1_tuples(self) -> None:
        # depths (3,3,3,3): each event has 2 non-zero alternates -> 4*2=8
        # single-event-change tuples, i.e. slots 2-9 as described in the
        # strategy doc.
        tuples = generate_index_tuples([3, 3, 3, 3])
        hamming1 = [t for t in tuples if sum(1 for x in t if x != 0) == 1]
        self.assertEqual(len(hamming1), 8)
        # tuples[0] is the sole Hamming-0 tuple; the next 8 must be exactly
        # the Hamming-1 set (slots 2-9 in the strategy doc's numbering).
        self.assertEqual(tuples[1:9], hamming1)

    def test_covers_full_cartesian_product(self) -> None:
        tuples = generate_index_tuples([2, 3])
        self.assertEqual(len(tuples), 6)
        self.assertEqual(len(set(tuples)), 6)


class BuildTrakeAnswers(unittest.TestCase):
    @staticmethod
    def _n4_candidates() -> list[list]:
        # 4 events, 5 well-separated candidates each -> every index tuple is
        # monotonic in time, so the only cap is max_total / candidate supply.
        return [
            [_candidate("v1", 100 + j * 10 + i, score=1.0 - i * 0.1) for i in range(5)]
            for j in range(4)
        ]

    def test_n4_fills_to_100_by_default(self) -> None:
        # depth_plan(4) budgets only 3*3*3*3 = 81 before filtering; fill_to_max
        # deepens the plan to use the empty 19 slots (P1-09 / slot leak).
        answers = build_trake_answers("v1", self._n4_candidates())
        self.assertEqual(len(answers), 100)
        self.assertEqual(len({a.frame_ids for a in answers}), 100)

    def test_fill_to_max_off_reproduces_the_planned_81(self) -> None:
        answers = build_trake_answers("v1", self._n4_candidates(), fill_to_max=False)
        self.assertEqual(len(answers), 81)

    def test_fill_is_append_only(self) -> None:
        # The extra slots must not reorder the ranks the planned depths already
        # produced: rank 1..81 identical with and without fill_to_max.
        base = build_trake_answers("v1", self._n4_candidates(), fill_to_max=False)
        filled = build_trake_answers("v1", self._n4_candidates(), fill_to_max=True)
        self.assertEqual([a.frame_ids for a in filled[:81]], [a.frame_ids for a in base])

    def test_fill_bounded_by_candidate_supply(self) -> None:
        # Only 2 candidates per event -> at most 2^4 = 16 distinct tuples exist;
        # fill_to_max must stop there, not spin trying to reach 100.
        event_candidates = [
            [_candidate("v1", 100 + j * 10 + i, score=1.0 - i * 0.1) for i in range(2)]
            for j in range(4)
        ]
        answers = build_trake_answers("v1", event_candidates)
        self.assertLessEqual(len(answers), 16)
        self.assertEqual(len({a.frame_ids for a in answers}), len(answers))

    def test_first_answer_is_best_per_event(self) -> None:
        event_candidates = [
            [_candidate("v1", 100 + j, score=1.0), _candidate("v1", 200 + j, score=0.5)]
            for j in range(3)
        ]
        answers = build_trake_answers("v1", event_candidates)
        self.assertEqual(answers[0].frame_ids, (100, 101, 102))

    def test_all_answers_share_video_id(self) -> None:
        event_candidates = [[_candidate("v1", 100 + j, score=1.0)] for j in range(3)]
        answers = build_trake_answers("v1", event_candidates)
        self.assertTrue(all(a.video_id == "v1" for a in answers))

    def test_respects_max_total_ceiling(self) -> None:
        event_candidates = [
            [_candidate("v1", i * 10 + j, score=1.0 - j * 0.01) for j in range(10)]
            for i in range(6)
        ]
        answers = build_trake_answers("v1", event_candidates, max_total=100)
        self.assertLessEqual(len(answers), 100)

    def test_empty_event_candidates_yields_no_answers(self) -> None:
        event_candidates = [[_candidate("v1", 1, score=1.0)], []]
        answers = build_trake_answers("v1", event_candidates)
        self.assertEqual(answers, [])

    def test_no_duplicate_tuples(self) -> None:
        event_candidates = [
            [_candidate("v1", 100 + j * 10 + i, score=1.0 - i * 0.1) for i in range(3)]
            for j in range(4)
        ]
        answers = build_trake_answers("v1", event_candidates)
        seen = {a.frame_ids for a in answers}
        self.assertEqual(len(seen), len(answers))


if __name__ == "__main__":
    unittest.main()
