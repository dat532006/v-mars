"""Tests for the 100-Slot Answer Builder (D-02 fix)."""

from __future__ import annotations

import unittest

from backend.aic.corpus import CorpusRow
from backend.aic.retrieval import Candidate
from backend.aic.slots import DEFAULT_TIER_SIZES, fill_slots, tier_sizes_from_thresholds


def _candidate(video_id: str, frame_idx: int, shot_id: int, score: float) -> Candidate:
    row = CorpusRow(
        row=frame_idx,
        video_id=video_id,
        n=frame_idx + 1,
        frame_idx=frame_idx,
        pts_time=float(frame_idx) / 25.0,
        shot_id=shot_id,
    )
    return Candidate(row=row, score=score)


class TierSizes(unittest.TestCase):
    def test_matches_official_thresholds(self) -> None:
        # (1,5,20,50,100) cumulative -> (1,4,15,30,50) per-tier sizes.
        self.assertEqual(tier_sizes_from_thresholds((1, 5, 20, 50, 100)), (1, 4, 15, 30, 50))
        self.assertEqual(sum(DEFAULT_TIER_SIZES), 100)


class FillSlots(unittest.TestCase):
    def test_top_candidate_is_slot_one(self) -> None:
        candidates = [
            _candidate("v1", 10, shot_id=0, score=0.9),
            _candidate("v1", 20, shot_id=1, score=0.8),
            _candidate("v1", 30, shot_id=2, score=0.7),
        ]
        result = fill_slots(candidates, tier_sizes=(1, 2))
        self.assertEqual(result[0].frame_id, 10)

    def test_dedupes_by_shot_within_tier(self) -> None:
        # 5 candidates but only 2 distinct shots -> only 2 slots can be
        # diverse-filled before falling back to shot reuse.
        candidates = [
            _candidate("v1", 10, shot_id=0, score=0.95),
            _candidate("v1", 11, shot_id=0, score=0.94),  # same shot as above
            _candidate("v1", 20, shot_id=1, score=0.90),
            _candidate("v1", 21, shot_id=1, score=0.89),  # same shot
            _candidate("v1", 30, shot_id=2, score=0.10),
        ]
        result = fill_slots(candidates, tier_sizes=(3,))
        picked_shots = [c.shot_key for c in result]
        # First 3 slots should cover 3 distinct shots (0, 1, 2), not repeat
        # shot 0 or 1 before shot 2 has been tried at least once.
        self.assertEqual(len(set(picked_shots)), 3)

    def test_never_submits_exact_duplicate_frame(self) -> None:
        candidates = [_candidate("v1", 10, shot_id=0, score=0.9)]
        result = fill_slots(candidates, tier_sizes=(1, 4))
        keys = [(c.video_id, c.frame_id) for c in result]
        self.assertEqual(len(keys), len(set(keys)))

    def test_falls_back_to_shot_reuse_when_pool_small(self) -> None:
        # Only 2 distinct shots but tier asks for 5 slots -> must still fill
        # all 5 (H1: never leave a slot empty) by reusing shots, without
        # duplicating an exact (video_id, frame_id).
        candidates = [
            _candidate("v1", 10, shot_id=0, score=0.9),
            _candidate("v1", 11, shot_id=0, score=0.85),
            _candidate("v1", 20, shot_id=1, score=0.8),
            _candidate("v1", 21, shot_id=1, score=0.75),
            _candidate("v1", 22, shot_id=1, score=0.7),
        ]
        result = fill_slots(candidates, tier_sizes=(5,))
        self.assertEqual(len(result), 5)

    def test_full_100_slot_fill_with_ample_pool(self) -> None:
        candidates = [_candidate("v1", i, shot_id=i, score=1.0 - i * 0.001) for i in range(500)]
        result = fill_slots(candidates)
        self.assertEqual(len(result), 100)
        # All shots distinct given 500 unique shots available.
        self.assertEqual(len({c.shot_key for c in result}), 100)


if __name__ == "__main__":
    unittest.main()
