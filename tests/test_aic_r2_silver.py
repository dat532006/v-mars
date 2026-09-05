from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.aic.r2_silver import (
    DEV_QUERY_IDS,
    HOLDOUT_QUERY_IDS,
    RescueLimits,
    SilverGtError,
    StageSnapshot,
    build_boundary_ledger,
    load_silver_gt,
    plan_video_rescue,
    ranking_metrics,
    split_query_ids,
)

FIXTURE = Path(__file__).parent / "fixtures" / "aic_r2_silver_gt_v1.jsonl"


def test_frozen_silver_gt_has_all_queries_types_confidence_and_split() -> None:
    records = load_silver_gt(FIXTURE)
    assert len(records) == 30
    assert {
        kind: sum(record.query_type == kind for record in records)
        for kind in ("KIS", "QA", "TRAKE")
    } == {
        "KIS": 19,
        "QA": 9,
        "TRAKE": 2,
    }
    assert {
        level: sum(record.confidence == level for record in records)
        for level in ("HIGH", "MEDIUM", "SUSPECT")
    } == {
        "HIGH": 15,
        "MEDIUM": 13,
        "SUSPECT": 2,
    }
    assert split_query_ids(records) == (DEV_QUERY_IDS, HOLDOUT_QUERY_IDS)
    assert len(load_silver_gt(FIXTURE, split="dev")) == 20
    assert len(load_silver_gt(FIXTURE, split="holdout")) == 10
    assert all(record.source_submission["label"] == "TEAM_14_8_SUBMISSION" for record in records)
    assert all(record.raw["flags"]["official_gt"] is False for record in records)


def test_raw_submission_identity_is_not_conflated_with_official_mapping() -> None:
    records = {record.query_id: record for record in load_silver_gt(FIXTURE)}
    assert records["q1"].reference["raw_frame_idx"] == 656
    assert records["q1"].reference["official_mapped_frame_idx"] == 656
    assert records["q27"].reference["raw_frame_idx"] == 400
    assert records["q27"].reference["official_mapped_frame_idx"] == 372
    assert records["q8"].mapped_frame_ids == (3772, 3868, 4043, 4096)
    assert records["q8"].reference["raw_frame_tuple"] == [3797, 3878, 4053, 4110]
    assert records["q30"].reference["answer"] == "nghêu"


def test_loader_fails_closed_if_silver_is_labeled_official(tmp_path: Path) -> None:
    raw = json.loads(FIXTURE.read_text(encoding="utf-8").splitlines()[0])
    raw["flags"]["official_gt"] = True
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps(raw) + "\n", encoding="utf-8")
    with pytest.raises(SilverGtError, match="non-official"):
        load_silver_gt(path)


def test_boundary_ledger_marks_observed_phase5_target_loss() -> None:
    record = load_silver_gt(FIXTURE)[0]
    present = ({"video_id": record.video_id, "frame_idx": record.mapped_frame_ids[0], "rank": 2},)
    ledger = build_boundary_ledger(
        record,
        (
            StageSnapshot("phase4", present),
            StageSnapshot("phase5_target", ()),
        ),
    )
    assert ledger["first_video_loss_stage"] == "phase5_target"
    assert ledger["first_frame_loss_stage"] == "phase5_target"
    assert ledger["failure_taxonomy"] == "VIDEO_LOSS_AT_PHASE5_TARGET"


def test_boundary_ledger_does_not_treat_optional_empty_branch_as_prune() -> None:
    record = load_silver_gt(FIXTURE)[0]
    present = ({"video_id": record.video_id, "frame_idx": record.mapped_frame_ids[0], "rank": 2},)
    ledger = build_boundary_ledger(
        record,
        (
            StageSnapshot("phase2b", present),
            StageSnapshot("phase4", (), loss_boundary=False),
            StageSnapshot("phase5_target", (), tracks_frame=False),
        ),
    )
    assert ledger["first_video_loss_stage"] == "phase5_target"
    assert ledger["first_frame_loss_stage"] is None
    assert ledger["failure_taxonomy"] == "VIDEO_LOSS_AT_PHASE5_TARGET"


def test_boundary_ledger_keeps_unobserved_stages_unknown_and_detects_x3_bury() -> None:
    record = load_silver_gt(FIXTURE)[0]
    candidates = tuple(
        {"video_id": "other", "frame_idx": index, "rank": index} for index in range(1, 25)
    ) + ({"video_id": record.video_id, "frame_idx": record.mapped_frame_ids[0], "rank": 25},)
    ledger = build_boundary_ledger(record, (StageSnapshot("x3_final", candidates),))
    assert ledger["first_video_loss_stage"] is None
    assert ledger["first_frame_loss_stage"] is None
    assert ledger["failure_taxonomy"] == "X3_BURY"
    assert (
        next(item for item in ledger["stages"] if item["stage"] == "phase5_target")["observed"]
        is False
    )


def test_ranking_metrics_use_official_mapped_frame_identity() -> None:
    record = load_silver_gt(FIXTURE)[26]
    ranked = {
        "q27": (
            {"video_id": record.video_id, "frame_idx": 400, "rank": 1},
            {"video_id": record.video_id, "frame_idx": 372, "rank": 2},
        )
    }
    metrics = ranking_metrics(
        (record,),
        ranked,
        shot_map={(record.video_id, 372): 4, (record.video_id, 400): 4},
    )
    assert metrics["video_at_1"] == 1.0
    assert metrics["frame_at_1"] == 0.0
    assert metrics["frame_at_5"] == 1.0
    assert metrics["median_frame_delta"] == 0
    assert metrics["same_shot_hit_rate"] == 1.0


def test_video_rescue_requires_a_low_confidence_trigger() -> None:
    quiet = plan_video_rescue(
        cross_arm_agreement=0.8,
        clue_coverage=0.9,
        top_rank_margin=0.2,
        phase3_low_confidence=False,
        requested_calls=2,
        requested_rows=2000,
    )
    triggered = plan_video_rescue(
        cross_arm_agreement=0.1,
        clue_coverage=0.9,
        top_rank_margin=0.2,
        phase3_low_confidence=False,
        requested_calls=1,
        requested_rows=500,
    )
    assert quiet.triggered is False
    assert quiet.extra_calls == quiet.extra_rows == 0
    assert triggered.triggered is True
    assert triggered.reason_codes == ("LOW_CROSS_ARM_AGREEMENT",)


def test_video_rescue_hard_caps_requested_work() -> None:
    plan = plan_video_rescue(
        cross_arm_agreement=0.0,
        clue_coverage=0.0,
        top_rank_margin=0.0,
        phase3_low_confidence=True,
        requested_calls=99,
        requested_rows=999_999,
        limits=RescueLimits(max_calls=2, max_rows=1200),
    )
    assert plan.extra_calls == 2
    assert plan.extra_rows == 1200
