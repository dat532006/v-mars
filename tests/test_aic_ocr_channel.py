"""Option-B candidate union and evidence wiring without a fourth arm."""

from __future__ import annotations

import numpy as np
import pytest

from backend.aic.corpus import Corpus, CorpusRow
from backend.aic.ocr_channel import merge_ocr_candidates
from backend.aic.ocr_index import OcrHit, OcrRecord, OcrSearchConfig
from backend.aic.retrieval import Candidate


def _row(row: int, video: str, frame: int, score_axis: float) -> tuple[CorpusRow, list[float]]:
    return (
        CorpusRow(
            row=row,
            video_id=video,
            n=row + 1,
            frame_idx=frame,
            pts_time=float(row),
            shot_id=row,
        ),
        [score_axis, 1.0 - score_axis],
    )


def test_supplemental_only_candidate_is_visually_scored_and_can_rise() -> None:
    first, feature0 = _row(0, "V1", 100, 0.9)
    supplemental, feature1 = _row(1, "V2", 200, 0.8)
    corpus = Corpus(
        features=np.array([feature0, feature1], dtype=np.float32),
        rows=[first, supplemental],
    )
    record = OcrRecord("V2", supplemental.n, "rare visible text", 0.9, 2, supplemental)
    hit = OcrHit(record=record, score=0.8)
    config = OcrSearchConfig(weight=0.5, max_per_video=None, max_per_shot=None)

    merged, evidence = merge_ocr_candidates(
        np.array([1.0, 0.0], dtype=np.float32),
        corpus,
        [Candidate(first, 0.9)],
        [hit],
        config,
    )

    assert [(candidate.video_id, candidate.frame_id) for candidate in merged] == [
        ("V2", 200),
        ("V1", 100),
    ]
    assert merged[0].score == pytest.approx(1.2)
    assert evidence[("V2", 200)]["ocr_score_contribution"] == pytest.approx(0.4)
    assert evidence[("V2", 200)]["ocr_text"] == "rare visible text"


def test_no_hits_is_the_exact_visual_fast_path() -> None:
    row, feature = _row(0, "V1", 100, 1.0)
    corpus = Corpus(features=np.array([feature], dtype=np.float32), rows=[row])
    visual = [Candidate(row, 0.75)]

    merged, evidence = merge_ocr_candidates(
        np.array([1.0, 0.0], dtype=np.float32),
        corpus,
        visual,
        [],
        OcrSearchConfig(),
    )

    assert merged == visual
    assert merged[0] is visual[0]
    assert evidence == {}


def test_cross_channel_duplicate_final_identity_is_not_double_counted() -> None:
    visual_row, feature0 = _row(0, "V1", 100, 1.0)
    duplicate_row = CorpusRow(
        row=1,
        video_id="V1",
        n=2,
        frame_idx=100,
        pts_time=1.0,
        shot_id=0,
    )
    corpus = Corpus(
        features=np.array([feature0, feature0], dtype=np.float32),
        rows=[visual_row, duplicate_row],
    )
    hit = OcrHit(OcrRecord("V1", 2, "text", 0.8, 1, duplicate_row), 0.6)

    merged, evidence = merge_ocr_candidates(
        np.array([1.0, 0.0], dtype=np.float32),
        corpus,
        [Candidate(visual_row, 1.0)],
        [hit],
        OcrSearchConfig(weight=0.5),
    )

    assert len(merged) == 1
    assert merged[0].row is visual_row
    assert merged[0].score == pytest.approx(1.3)
    assert list(evidence) == [("V1", 100)]


def test_default_bound_has_room_beyond_the_full_visual_pool() -> None:
    rows = [
        CorpusRow(
            row=index,
            video_id=f"V{index:04d}",
            n=1,
            frame_idx=index,
            pts_time=0.0,
            shot_id=0,
        )
        for index in range(3001)
    ]
    corpus = Corpus(features=np.ones((3001, 1), dtype=np.float32), rows=rows)
    visual = [Candidate(row, 1.0) for row in rows[:3000]]
    supplemental = rows[-1]
    hit = OcrHit(OcrRecord(supplemental.video_id, 1, "rare", 0.9, 1, supplemental), 1.0)

    merged, _ = merge_ocr_candidates(
        np.array([1.0], dtype=np.float32),
        corpus,
        visual,
        [hit],
        OcrSearchConfig(weight=0.1),
    )

    assert len(merged) == 3001
    assert (supplemental.video_id, supplemental.frame_idx) in {
        (candidate.video_id, candidate.frame_id) for candidate in merged
    }
