"""Smoke tests for the bounded Phase 3 calibration sweep."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.aic.search_v2.interfaces import RetrievalBundleV1
from scripts.aic_searchv2_calibrate import (
    MAX_VIDEOS_SWEEP,
    STRATEGY_SWEEP,
    CalibrationBlocked,
    load_current_year_rows,
    load_regression_cases,
    run_sweep,
)

ROOT = Path(__file__).resolve().parents[1]
PHASE1C_FIXTURE = ROOT / "tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl"
X6_FIXTURE = ROOT / "tests/fixtures/aic_search_v2_phase3plus_bundles_v1.jsonl"
REGRESSION_SET = ROOT / "docs/Reports/Round1/AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json"


def _first_retrieval_bundle() -> RetrievalBundleV1:
    records = [json.loads(line) for line in X6_FIXTURE.read_text(encoding="utf-8").splitlines()]
    return RetrievalBundleV1.from_record(next(row for row in records if "canonical_digest" in row))


def test_calibration_inputs_have_exact_authoritative_counts() -> None:
    assert len(load_current_year_rows(PHASE1C_FIXTURE)) == 25
    cases = load_regression_cases(REGRESSION_SET)
    assert len(cases) == 9
    assert {case["expected_ground_truth"] for case in cases} == {"NEEDS_GROUND_TRUTH"}
    assert len(MAX_VIDEOS_SWEEP) * len(STRATEGY_SWEEP) == 12


def test_calibration_smoke_writes_only_requested_artifacts(tmp_path: Path) -> None:
    bundle = _first_retrieval_bundle()
    case = {
        "query_id": bundle.query.query_id,
        "round1_submitted": {"video_id": "L01_V001"},
        "expected_ground_truth": "NEEDS_GROUND_TRUTH",
    }

    summary = run_sweep(
        bundles=[bundle],
        regression_cases=[case],
        output_dir=tmp_path / "calibration",
        max_videos_values=[5],
        strategies=[("S1", "clue_rrf_sum")],
    )

    assert summary["retrieval_build_count"] == 1
    assert summary["aggregation_run_count"] == 1
    assert summary["metric_name"] == "video_rank_of_round1_submission"
    assert summary["metric_is_accuracy"] is False
    assert summary["human_decision_pending"] is True
    assert {path.name for path in (tmp_path / "calibration").iterdir()} == {
        "aggregation_measurements.jsonl",
        "retrieval_bundles.jsonl",
        "summary.json",
    }


def test_calibration_refuses_to_write_under_backend() -> None:
    with pytest.raises(CalibrationBlocked, match="backend"):
        run_sweep(
            bundles=[_first_retrieval_bundle()],
            regression_cases=[],
            output_dir=ROOT / "backend/phase3_calibration",
            max_videos_values=[5],
            strategies=[("S1", "clue_rrf_sum")],
        )
