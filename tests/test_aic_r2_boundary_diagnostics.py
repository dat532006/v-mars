"""Contract tests for the R2 Boundary/X3 diagnostic-only ledger."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

from backend.aic.r2_boundary_diagnostics import (
    BOUNDARY_ORDER,
    BoundaryDiagnosticError,
    analyze_checkpoint,
)
from backend.aic.r2_paired_phase5 import PairedPhase5Error, canonical_json_bytes
from tests.test_aic_r2_paired_phase5 import _neutral_checkpoint


def _silver(*, frame_idx: int = 1001, official_n: int = 2) -> dict:
    return {
        "schema": "aic.r2.silver_gt.v1",
        "query_id": "q12",
        "query_type": "QA",
        "reference": {
            "video_id": "L21_V001",
            "official_mapped_frame_idx": frame_idx,
            "official_n": official_n,
        },
        "flags": {
            "silver_gt": True,
            "engineering_gt": True,
            "official_gt": False,
        },
    }


def _shot_map(checkpoint: dict) -> dict[tuple[str, int], int]:
    output = {
        (str(row["video_id"]), int(row["frame_idx"])): int(row["shot_id"])
        for row in checkpoint["official_identity_rows"]
    }
    for candidate in checkpoint["source"]["candidates"]:
        output.setdefault((str(candidate["video_id"]), int(candidate["frame_idx"])), 1000)
    return output


def test_boundary_ledger_is_deterministic_ordered_and_official_identity_safe() -> None:
    checkpoint = _neutral_checkpoint()
    first = analyze_checkpoint(checkpoint, _silver(), shot_map=_shot_map(checkpoint))
    second = analyze_checkpoint(checkpoint, _silver(), shot_map=_shot_map(checkpoint))
    assert canonical_json_bytes(first) == canonical_json_bytes(second)
    assert tuple(item["boundary"] for item in first["boundaries"]) == BOUNDARY_ORDER
    assert first["reference"] == {
        "video_id": "L21_V001",
        "frame_idx": 1001,
        "official_n": 2,
        "shot_id": 0,
    }
    assert all(item["artifact_digest"] for item in first["boundaries"])


def test_retain1_counterfactual_separates_exact_identity_from_authoritative_same_shot() -> None:
    checkpoint = _neutral_checkpoint()
    trace = analyze_checkpoint(checkpoint, _silver(), shot_map=_shot_map(checkpoint))
    by_stage = {item["boundary"]: item for item in trace["boundaries"]}
    assert by_stage["B6_WITHIN_VIDEO_FULL_DEPTH"]["exact_frame_rank"] == 2
    assert by_stage["B7_PHASE5_RETAIN_1_PER_CLUE"]["exact_frame_present"] is False
    assert by_stage["B7_PHASE5_RETAIN_1_PER_CLUE"]["same_shot_present"] is True
    assert trace["depth_counterfactual"]["exact_at_depth_1"] is False
    assert trace["depth_counterfactual"]["exact_at_depth_3"] is True
    assert trace["depth_counterfactual"]["same_shot_at_depth_1"] is True


def test_x3_input_and_output_ranks_are_computed_from_distinct_boundaries() -> None:
    checkpoint = _neutral_checkpoint()
    trace = analyze_checkpoint(checkpoint, _silver(), shot_map=_shot_map(checkpoint))
    by_stage = {item["boundary"]: item for item in trace["boundaries"]}
    before = by_stage["B10_X3_INPUT"]
    after = by_stage["B11_X3_FINAL_100"]
    assert before["candidate_count"] >= 100
    assert after["candidate_count"] == 100
    assert before["score_components"]["rank_semantics"] == "best_source_rank_before_rrf"
    assert after["score_components"]["rrf_k"] == 3


def test_missing_reference_shot_fails_closed() -> None:
    checkpoint = _neutral_checkpoint()
    shot_map = _shot_map(checkpoint)
    shot_map.pop(("L21_V001", 1001))
    with pytest.raises(BoundaryDiagnosticError, match="reference shot unavailable"):
        analyze_checkpoint(checkpoint, _silver(), shot_map=shot_map)


def test_missing_checkpoint_stage_fails_closed() -> None:
    checkpoint = copy.deepcopy(_neutral_checkpoint())
    checkpoint.pop("temporal")
    with pytest.raises((PairedPhase5Error, KeyError)):
        analyze_checkpoint(checkpoint, _silver(), shot_map=_shot_map(_neutral_checkpoint()))


def test_trake_and_silver_labels_do_not_enter_production_localization_code() -> None:
    production = Path("backend/aic/search_v2/localization.py").read_text(encoding="utf-8")
    assert "aic_r2_silver_gt_v1" not in production
    assert "SILVER_REFERENCE" not in production
    checkpoint = _neutral_checkpoint()
    silver = _silver()
    silver["query_id"] = "q8"
    silver["query_type"] = "TRAKE"
    with pytest.raises(BoundaryDiagnosticError, match="mismatch"):
        analyze_checkpoint(checkpoint, silver, shot_map=_shot_map(checkpoint))
