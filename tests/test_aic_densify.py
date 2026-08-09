"""Tests for density-aware slot filling (A1 fix for the narrow-[s,e] risk)."""

from __future__ import annotations

import unittest

from backend.aic.corpus import Corpus, CorpusRow
from backend.aic.densify import (
    INTERPOLATING_DENSITY_PLAN,
    MAPPED_ONLY_DENSITY_PLAN,
    NeighborSpans,
    count_interpolated,
    densify_candidates,
    expand_anchor,
    fill_slots_dense,
)
from backend.aic.retrieval import Candidate
from backend.aic.slots import fill_slots


def _row(row: int, video_id: str, n: int, frame_idx: int, shot_id: int) -> CorpusRow:
    return CorpusRow(
        row=row,
        video_id=video_id,
        n=n,
        frame_idx=frame_idx,
        pts_time=frame_idx / 25.0,
        shot_id=shot_id,
    )


def _candidate(row: CorpusRow, score: float) -> Candidate:
    return Candidate(row=row, score=score)


def _make_corpus(rows: list[CorpusRow]) -> Corpus:
    import numpy as np

    return Corpus(features=np.zeros((len(rows), 4), dtype="float32"), rows=rows)


class ExpandAnchorTests(unittest.TestCase):
    def test_k1_returns_only_anchor(self) -> None:
        rows = [_row(0, "v1", 1, 100, 0), _row(1, "v1", 2, 200, 1)]
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        cand = _candidate(rows[0], 0.9)
        self.assertEqual(expand_anchor(cand, spans, 1), [100])

    def test_expansion_bounded_by_open_interval(self) -> None:
        rows = [_row(0, "v1", 1, 100, 0), _row(1, "v1", 2, 150, 1), _row(2, "v1", 3, 300, 2)]
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        cand = _candidate(rows[1], 0.9)  # anchor=150, prev=100, next=300
        frames = expand_anchor(cand, spans, 4)
        for f in frames:
            self.assertGreater(f, 100)
            self.assertLess(f, 300)
        self.assertIn(150, frames)
        self.assertEqual(len(frames), len(set(frames)))

    def test_ordered_by_distance_from_anchor(self) -> None:
        rows = [_row(0, "v1", 1, 100, 0), _row(1, "v1", 2, 150, 1), _row(2, "v1", 3, 300, 2)]
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        cand = _candidate(rows[1], 0.9)
        frames = expand_anchor(cand, spans, 3)
        distances = [abs(f - 150) for f in frames]
        self.assertEqual(distances, sorted(distances))
        self.assertEqual(frames[0], 150)

    def test_no_room_on_either_side_returns_anchor_only(self) -> None:
        # Back-to-back keyframes: prev=149, anchor=150, next=151 -> no open gap.
        rows = [_row(0, "v1", 1, 149, 0), _row(1, "v1", 2, 150, 1), _row(2, "v1", 3, 151, 2)]
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        cand = _candidate(rows[1], 0.9)
        self.assertEqual(expand_anchor(cand, spans, 5), [150])

    def test_first_keyframe_has_no_left_expansion(self) -> None:
        rows = [_row(0, "v1", 1, 100, 0), _row(1, "v1", 2, 300, 1)]
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        cand = _candidate(rows[0], 0.9)  # first keyframe: prev=None
        frames = expand_anchor(cand, spans, 4)
        self.assertTrue(all(f >= 100 for f in frames))

    def test_last_keyframe_has_no_right_expansion(self) -> None:
        rows = [_row(0, "v1", 1, 100, 0), _row(1, "v1", 2, 300, 1)]
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        cand = _candidate(rows[1], 0.9)  # last keyframe: next=None
        frames = expand_anchor(cand, spans, 4)
        self.assertTrue(all(f <= 300 for f in frames))


class DensifyCandidatesTests(unittest.TestCase):
    """densify_candidates: keyframe candidates -> interpolated frame candidates."""

    def _spans_and_cands(self):
        rows = [_row(0, "v1", 1, 100, 0), _row(1, "v1", 2, 200, 1), _row(2, "v1", 3, 300, 2)]
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        cands = [_candidate(rows[0], 0.9), _candidate(rows[1], 0.8)]
        return spans, cands, rows

    def test_per_anchor_1_is_identity(self) -> None:
        spans, cands, _ = self._spans_and_cands()
        self.assertEqual(densify_candidates(cands, spans, 1), cands)

    def test_expands_each_anchor_into_multiple_frames(self) -> None:
        spans, cands, _ = self._spans_and_cands()
        out = densify_candidates(cands, spans, 3)
        self.assertGreater(len(out), len(cands))
        # Every original keyframe frame_id is still present (offset-0 anchor).
        frame_ids = {c.frame_id for c in out}
        self.assertIn(100, frame_ids)
        self.assertIn(200, frame_ids)

    def test_interpolated_candidates_flagged_and_bounded(self) -> None:
        spans, cands, _ = self._spans_and_cands()
        out = densify_candidates(cands, spans, 3)
        interp = [c for c in out if c.is_interpolated]
        self.assertTrue(interp, "expected at least one interpolated frame")
        for c in interp:
            self.assertNotEqual(c.frame_id, c.row.frame_idx)
            self.assertGreater(c.frame_id, 100)  # inside the open gap
            self.assertLess(c.frame_id, 300)

    def test_interpolated_inherits_anchor_score(self) -> None:
        spans, cands, _ = self._spans_and_cands()
        out = densify_candidates(cands, spans, 4)
        for c in out:
            self.assertIn(c.score, (0.9, 0.8))

    def test_output_deduplicated_and_score_sorted(self) -> None:
        spans, cands, _ = self._spans_and_cands()
        out = densify_candidates(cands, spans, 4)
        keys = [(c.video_id, c.frame_id) for c in out]
        self.assertEqual(len(keys), len(set(keys)))
        scores = [c.score for c in out]
        self.assertEqual(scores, sorted(scores, reverse=True))


def _diverse_pool(n_shots: int, video_id: str = "v1") -> tuple[list[CorpusRow], list[Candidate]]:
    # One keyframe per shot, spaced 100 frames apart, descending score.
    rows = [_row(i, video_id, i + 1, 1000 + i * 100, shot_id=i) for i in range(n_shots)]
    candidates = [_candidate(r, score=1.0 - i * 0.001) for i, r in enumerate(rows)]
    return rows, candidates


class FillSlotsDenseTests(unittest.TestCase):
    def test_default_plan_matches_fill_slots_exactly(self) -> None:
        rows, candidates = _diverse_pool(200)
        corpus = _make_corpus(rows)
        spans = NeighborSpans.from_corpus(corpus)

        flat = fill_slots(candidates)
        dense = fill_slots_dense(candidates, spans)

        self.assertEqual(len(flat), len(dense))
        for f, d in zip(flat, dense):
            self.assertEqual(f.video_id, d.video_id)
            self.assertEqual(f.frame_id, d.frame_id)

    def test_first_20_slots_identical_between_default_and_flat_plan(self) -> None:
        rows, candidates = _diverse_pool(200)
        corpus = _make_corpus(rows)
        spans = NeighborSpans.from_corpus(corpus)

        flat = fill_slots(candidates)
        dense = fill_slots_dense(candidates, spans, density_plan=INTERPOLATING_DENSITY_PLAN)

        # Tiers 1-3 cumulative = 1 + 4 + 15 = 20 slots; R@1/R@5/R@20 must never
        # regress regardless of density applied to the cheap tail tiers.
        for i in range(20):
            self.assertEqual(flat[i].video_id, dense[i].video_id)
            self.assertEqual(flat[i].frame_id, dense[i].frame_id)

    def test_always_100_slots_no_duplicate_frames(self) -> None:
        rows, candidates = _diverse_pool(200)
        corpus = _make_corpus(rows)
        spans = NeighborSpans.from_corpus(corpus)

        for plan in (MAPPED_ONLY_DENSITY_PLAN, INTERPOLATING_DENSITY_PLAN):
            with self.subTest(plan=plan):
                dense = fill_slots_dense(candidates, spans, density_plan=plan)
                self.assertEqual(len(dense), 100)
                keys = [(s.video_id, s.frame_id) for s in dense]
                self.assertEqual(len(keys), len(set(keys)))

    def test_densified_tiers_produce_more_than_one_frame_per_anchor(self) -> None:
        rows, candidates = _diverse_pool(200)
        corpus = _make_corpus(rows)
        spans = NeighborSpans.from_corpus(corpus)

        dense = fill_slots_dense(candidates, spans, density_plan=INTERPOLATING_DENSITY_PLAN)
        # Tier 5 (last 50 slots, density 3) should include some nonzero offsets.
        tail = dense[50:100]
        self.assertTrue(any(s.offset != 0 for s in tail))

    def test_default_plan_is_mapped_only(self) -> None:
        rows, candidates = _diverse_pool(200)
        corpus = _make_corpus(rows)
        spans = NeighborSpans.from_corpus(corpus)
        mapped = {row.frame_idx for row in rows}

        slots = fill_slots_dense(candidates, spans)

        self.assertTrue(all(slot.offset == 0 for slot in slots))
        self.assertTrue(all(slot.frame_id in mapped for slot in slots))

    def test_count_interpolated(self) -> None:
        rows, candidates = _diverse_pool(200)
        spans = NeighborSpans.from_corpus(_make_corpus(rows))

        mapped = fill_slots_dense(candidates, spans)
        interpolated = fill_slots_dense(candidates, spans, density_plan=INTERPOLATING_DENSITY_PLAN)
        self.assertEqual(count_interpolated(mapped), 0)
        self.assertGreater(count_interpolated(interpolated), 0)

    def test_mismatched_lengths_raise(self) -> None:
        rows, candidates = _diverse_pool(10)
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        with self.assertRaises(ValueError):
            fill_slots_dense(candidates, spans, tier_sizes=(1, 2), density_plan=(1, 1, 1))

    def test_zero_density_rejected(self) -> None:
        rows, candidates = _diverse_pool(10)
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        with self.assertRaises(ValueError):
            fill_slots_dense(candidates, spans, tier_sizes=(1,), density_plan=(0,))

    def test_thin_pool_still_fills_via_top_up(self) -> None:
        # Only 3 distinct shots but tier asks for more slots than that.
        rows, candidates = _diverse_pool(3)
        corpus = _make_corpus(rows)
        spans = NeighborSpans.from_corpus(corpus)
        dense = fill_slots_dense(candidates, spans, tier_sizes=(5,), density_plan=(1,))
        self.assertEqual(len(dense), 5)


class NeighborSpansTests(unittest.TestCase):
    def test_edges_are_none(self) -> None:
        rows = [_row(0, "v1", 1, 100, 0), _row(1, "v1", 2, 200, 1), _row(2, "v1", 3, 300, 2)]
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        self.assertIsNone(spans.prev_frame[0])
        self.assertEqual(spans.next_frame[0], 200)
        self.assertEqual(spans.prev_frame[1], 100)
        self.assertEqual(spans.next_frame[1], 300)
        self.assertEqual(spans.prev_frame[2], 200)
        self.assertIsNone(spans.next_frame[2])

    def test_independent_per_video(self) -> None:
        rows = [
            _row(0, "v1", 1, 100, 0),
            _row(1, "v2", 1, 50, 0),
            _row(2, "v1", 2, 200, 1),
            _row(3, "v2", 2, 80, 1),
        ]
        spans = NeighborSpans.from_corpus(_make_corpus(rows))
        # v1 row 0 (frame 100) neighbors only within v1, not v2's frame 50/80.
        self.assertIsNone(spans.prev_frame[0])
        self.assertEqual(spans.next_frame[0], 200)


if __name__ == "__main__":
    unittest.main()
