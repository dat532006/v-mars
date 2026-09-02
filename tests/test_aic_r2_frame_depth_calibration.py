"""Focused gates for the replay-only R2 5x1-versus-5x3 calibration."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import pytest

from backend.aic.r2_frame_depth_calibration import (
    BASELINE_5X1,
    CANDIDATE_5X3,
    MAX_EXPERIMENTAL_LOCALIZATIONS,
    FrameDepthCalibrationError,
    policy_difference_only_max_frames_per_clue,
    replay_frame_depth_policy,
    score_frame_depth_outputs,
)
from backend.aic.r2_paired_phase5 import assert_no_evaluation_labels, canonical_sha256
from backend.aic.search_v2.localization import PHASE5_CONTEST_MAX_FRAMES_PER_CLUE
from tests.test_aic_r2_paired_phase5 import _neutral_checkpoint


def _recompute(checkpoint: dict) -> None:
    checkpoint["official_identity_digest"] = canonical_sha256(checkpoint["official_identity_rows"])
    payload = dict(checkpoint)
    payload.pop("checkpoint_digest", None)
    checkpoint["checkpoint_digest"] = canonical_sha256(payload)


def test_frame_depth_policies_change_only_ordered_prefix_depth() -> None:
    assert policy_difference_only_max_frames_per_clue()
    assert BASELINE_5X1.max_refinement_videos == CANDIDATE_5X3.max_refinement_videos == 5
    assert BASELINE_5X1.max_frames_per_clue == 1
    assert CANDIDATE_5X3.max_frames_per_clue == 3
    assert BASELINE_5X1.shot_diverse is CANDIDATE_5X3.shot_diverse is False
    assert PHASE5_CONTEST_MAX_FRAMES_PER_CLUE == 1


def test_both_depths_use_same_upstream_and_replay_deterministically() -> None:
    checkpoint = _neutral_checkpoint()
    baseline_a, _ = replay_frame_depth_policy(checkpoint, BASELINE_5X1)
    baseline_b, _ = replay_frame_depth_policy(checkpoint, BASELINE_5X1)
    candidate_a, _ = replay_frame_depth_policy(checkpoint, CANDIDATE_5X3)
    candidate_b, _ = replay_frame_depth_policy(checkpoint, CANDIDATE_5X3)

    assert canonical_sha256(baseline_a) == canonical_sha256(baseline_b)
    assert canonical_sha256(candidate_a) == canonical_sha256(candidate_b)
    assert baseline_a["checkpoint_digest"] == candidate_a["checkpoint_digest"]
    assert baseline_a["shared_evidence"] == candidate_a["shared_evidence"]
    assert [row["rank_within_video"] for row in baseline_a["retained"]] == [1]
    assert [row["rank_within_video"] for row in candidate_a["retained"]] == [1, 2, 3]


def test_experimental_depth_preserves_official_identity_and_finite_capacity() -> None:
    output, outcome = replay_frame_depth_policy(_neutral_checkpoint(), CANDIDATE_5X3)
    assert len(output["ranked"]) == 100
    assert all(row["official_n"] >= 1 and row["frame_idx"] >= 0 for row in output["ranked"])
    assert len(outcome.refinement.evidence) <= MAX_EXPERIMENTAL_LOCALIZATIONS
    assert len(outcome.adjusted_localization.localizations) <= MAX_EXPERIMENTAL_LOCALIZATIONS
    assert outcome.refinement.bounds.max_unique_candidates == 5 * 3 * 3
    assert outcome.adjusted_localization.bounds.max_unique_candidates == 5 * 3 * 3
    assert_no_evaluation_labels(output)


def test_depth_three_fails_closed_when_frozen_run_has_only_two_candidates() -> None:
    checkpoint = _neutral_checkpoint()
    run = checkpoint["within_video_runs"][0]
    run["observed_candidates"] = run["observed_candidates"][:2]
    run["rows_scored"] = 2
    _recompute(checkpoint)

    with pytest.raises(FrameDepthCalibrationError, match="cannot represent depth 3"):
        replay_frame_depth_policy(checkpoint, CANDIDATE_5X3)


@dataclass(frozen=True)
class _Record:
    query_id: str
    query_type: str
    video_id: str
    mapped_frame_ids: tuple[int, ...]


def test_scoring_excludes_q8_q21_trake_controls() -> None:
    checkpoint = _neutral_checkpoint()
    baseline, _ = replay_frame_depth_policy(checkpoint, BASELINE_5X1)
    candidate, _ = replay_frame_depth_policy(checkpoint, CANDIDATE_5X3)
    records = (
        _Record("q12", "QA", "L21_V001", (1000,)),
        _Record("q8", "TRAKE", "L21_V008", (8,)),
        _Record("q21", "TRAKE", "L21_V021", (21,)),
    )
    result = score_frame_depth_outputs(
        records,
        {"q12": checkpoint},
        {"q12": baseline},
        {"q12": candidate},
        reference_shot_by_query={"q12": 0},
    )
    assert result["applicable_query_count"] == 1
    assert result["trake_excluded_query_ids"] == ["q8", "q21"]


def test_q30_structurer_and_silver_fixture_match_immutable_v3_identity() -> None:
    manifest = json.loads(
        Path(
            "docs/Reports/Round2/data/r2_retrospective_paired_phase5_closeout_manifest_v3.json"
        ).read_text(encoding="utf-8")
    )
    for path in (
        Path("backend/aic/search_v2/semantic_structurer.py"),
        Path("tests/fixtures/aic_r2_silver_gt_v1.jsonl"),
    ):
        expected = manifest["frozen_artifact_hashes"][str(path).replace("/", "\\")]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
