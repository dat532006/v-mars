"""Pre-T3.2 candidate union/dedupe/baseline-order contract."""

from __future__ import annotations

import json
from dataclasses import asdict

import pytest

from backend.aic.candidate_pool import union_ranked_candidate_rows
from backend.aic.corpus import CorpusRow


def _row(row: int, video_id: str, n: int, frame_idx: int) -> CorpusRow:
    return CorpusRow(
        row=row,
        video_id=video_id,
        n=n,
        frame_idx=frame_idx,
        pts_time=float(n),
        shot_id=n,
    )


def _bytes(rows: list[CorpusRow]) -> bytes:
    return json.dumps([asdict(row) for row in rows], separators=(",", ":")).encode()


def test_supplemental_only_row_enters_the_union_after_visual_rows() -> None:
    visual = [_row(0, "V1", 1, 100), _row(1, "V2", 1, 200)]
    supplemental = [_row(2, "V3", 1, 300)]

    merged = union_ranked_candidate_rows(visual, supplemental, max_candidates=10)

    assert [(row.video_id, row.frame_idx) for row in merged] == [
        ("V1", 100),
        ("V2", 200),
        ("V3", 300),
    ]


def test_cross_channel_duplicate_final_identity_appears_once() -> None:
    visual = [_row(0, "V1", 1, 100)]
    supplemental = [_row(0, "V1", 1, 100), _row(1, "V2", 1, 200)]

    merged = union_ranked_candidate_rows(visual, supplemental, max_candidates=10)

    assert [(row.video_id, row.frame_idx) for row in merged] == [("V1", 100), ("V2", 200)]
    assert merged[0] is visual[0]


def test_distinct_ordinals_with_one_final_frame_are_deduplicated() -> None:
    visual = [_row(0, "V1", 7, 585)]
    supplemental = [_row(1, "V1", 8, 585)]

    merged = union_ranked_candidate_rows(visual, supplemental, max_candidates=10)

    assert len(merged) == 1
    assert merged[0].n == 7
    assert merged[0].frame_idx == 585


def test_gate_off_is_byte_identical_to_the_visual_baseline() -> None:
    # Keep a deliberate duplicate to prove the gate-off path is not a hidden
    # cleanup or behavior change.
    visual = [_row(0, "V1", 7, 585), _row(1, "V1", 8, 585)]

    merged = union_ranked_candidate_rows(visual, [], max_candidates=100)

    assert all(after is before for after, before in zip(merged, visual, strict=True))
    assert _bytes(merged) == _bytes(visual)


def test_candidate_union_has_an_explicit_overall_bound() -> None:
    visual = [_row(0, "V1", 1, 100)]
    supplemental = [_row(i, f"V{i}", 1, i * 100) for i in range(2, 10)]

    assert len(union_ranked_candidate_rows(visual, supplemental, max_candidates=3)) == 3
    with pytest.raises(ValueError, match="max_candidates must be positive"):
        union_ranked_candidate_rows(visual, supplemental, max_candidates=0)
