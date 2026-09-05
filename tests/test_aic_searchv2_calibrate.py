"""Smoke tests for the bounded Phase 3 calibration sweep."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.aic.search_v2.interfaces import RetrievalBundleV1
from scripts.aic_searchv2_calibrate import (
    BEAM_WIDTH_SWEEP,
    MAX_FRAMES_PER_STEP_SWEEP,
    MAX_VIDEOS_SWEEP,
    ORDER_WEIGHT_SWEEP,
    STRATEGY_SWEEP,
    CalibrationBlocked,
    load_current_year_rows,
    load_regression_cases,
    load_retrieval_bundles,
    run_phase4_sweep,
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


def test_phase4_sweep_declares_the_exact_36_configuration_grid() -> None:
    assert len(BEAM_WIDTH_SWEEP) == 4
    assert len(MAX_FRAMES_PER_STEP_SWEEP) == 3
    assert len(ORDER_WEIGHT_SWEEP) == 3
    assert len(BEAM_WIDTH_SWEEP) * len(MAX_FRAMES_PER_STEP_SWEEP) * len(ORDER_WEIGHT_SWEEP) == 36
    assert 25 * 36 == 900


def test_phase4_smoke_measures_without_claiming_ground_truth(tmp_path: Path) -> None:
    bundle = _first_retrieval_bundle()
    case = {
        "query_id": bundle.query.query_id,
        "round1_submitted": {"video_id": "L01_V001"},
        "expected_ground_truth": "NEEDS_GROUND_TRUTH",
    }

    summary = run_phase4_sweep(
        bundles=[bundle],
        regression_cases=[case],
        output_dir=tmp_path / "phase4",
        beam_widths=[1, 2],
        max_frames_values=[2],
        order_weights=["neutral"],
    )

    assert summary["phase"] == "phase4"
    assert summary["temporal_run_count"] == 2
    assert summary["configuration_count"] == 2
    assert summary["metric_is_accuracy"] is False
    assert summary["ground_truth_available"] is False
    assert summary["human_decision_pending"] is True
    assert summary["aggregation_max_videos"] == 50
    assert summary["aggregation_strategy"] == "normalized_soft_coverage"
    assert {path.name for path in (tmp_path / "phase4").iterdir()} == {
        "temporal_measurements.jsonl",
        "summary.json",
    }


def test_phase4_sweep_reuses_bundles_instead_of_rerunning_retrieval(tmp_path: Path) -> None:
    """The sweep must not need a live corpus: it consumes serialised bundles."""

    payload = tmp_path / "retrieval_bundles.jsonl"
    payload.write_text(
        json.dumps(_first_retrieval_bundle().to_record(), ensure_ascii=False),
        encoding="utf-8",
    )

    bundles = load_retrieval_bundles(payload)

    assert len(bundles) == 1
    assert bundles[0] == _first_retrieval_bundle()


def test_phase4_sweep_refuses_to_write_under_backend() -> None:
    with pytest.raises(CalibrationBlocked, match="backend"):
        run_phase4_sweep(
            bundles=[_first_retrieval_bundle()],
            regression_cases=[],
            output_dir=ROOT / "backend/phase4_calibration",
            beam_widths=[1],
            max_frames_values=[1],
            order_weights=["neutral"],
        )
